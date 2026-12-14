"""Offline comparisons only. No device operations or runtime tuning."""
import json
import math
from pathlib import Path
import re
import sys

def configs():
    keys = ('PSI PSI_DEFAULT_DISABLED MEMCG MEMCG_SWAP ZRAM ZRAM_DEF_COMP_LZ4 '
            'ZRAM_DEF_COMP_ZSTD ZRAM_WRITEBACK ZRAM_DEDUP ZSMALLOC SWAP '
            'ZSWAP LRU_GEN LRU_GEN_ENABLED COMPACTION UCLAMP_TASK').split()
    for name in ('legacy', 'gki'):
        data = Path(name+'.config').read_text()
        cfg = dict(re.findall(r'^CONFIG_(\w+)=(.+)$',data,re.M))
        if len(cfg) < 100:
            raise ValueError('Missing kernel options')
        print('::notice::'+name+' '+' '.join(k+'='+cfg.get(k,'-') for k in keys))

def percentile(seq,p):
    return sorted(seq)[math.ceil(len(seq)*p/100)-1]

def metrics(row):
    result = {}
    for name in ['cold','warm','hot','frame']:
        seq = row[name]
        if not isinstance(seq,list) or len(seq)<(1000 if name=='frame' else 30):
            raise ValueError('Insufficient '+name+' samples')
        if any(type(n) not in (int,float) or not math.isfinite(n) or n<=0 for n in seq):
            raise ValueError('Invalid duration')
        for p in ([99,100] if name=='frame' else [50,95]):
            result[name+str(p)] = percentile(seq,p)
        if name=='frame':
            result['over100ms_fraction'] = sum(t>100 for t in seq)/len(seq)
    for key in ['reloads','switches','anrs','foreground_kills']:
        if type(row[key]) is not int or row[key]<0:
            raise ValueError('Invalid count')
    if row['switches']<30 or row['reloads']>row['switches']:
        raise ValueError('Invalid switching sample')
    result['reload_rate'] = row['reloads']/row['switches']
    return result

def compare(old,new):
    a,b = metrics(old),metrics(new)
    flags = [k for k in a if b[k]>a[k]*(1 if k in ('reload_rate','over100ms_fraction') else 1.05)]
    flags += [k for k in ('anrs','foreground_kills') if new[k]]
    if b['frame100']>=700:
        flags.append('long_freeze')
    return dict(baseline=a,candidate=b,review=flags)

def test():
    base = dict(cold=[900]*30,warm=[450]*30,hot=[200]*30,frame=[16]*1000,
                reloads=1,switches=30,anrs=0,foreground_kills=0)
    assert not compare(base,base)['review']
    for field,value,flag in [('cold',[900]*28+[1600]*2,'cold95'),
                             ('frame',[16]*999+[800],'long_freeze'),
                             ('reloads',2,'reload_rate'),('anrs',1,'anrs'),
                             ('foreground_kills',1,'foreground_kills')]:
        assert flag in compare(base,{**base,field:value})['review']
    for bad in [{}, {**base,'hot':[]}, {**base,'frame':[float('nan')]*1000},
                {**base,'switches':0},{**base,'reloads':31}]:
        try:
            compare(base,bad)
        except (ValueError,KeyError):
            continue
        raise AssertionError('Invalid sample accepted')
    print('::notice::PF02 synthetic checks passed. No phone performance measured.')

if __name__=='__main__':
    if sys.argv[1:]==['--test']:
        test()
    elif sys.argv[1:]==['--config']:
        configs()
    else:
        report = json.loads(Path(sys.argv[1]).read_text())
        if not report:
            raise ValueError('No scenarios')
        for scenario, pair in report.items():
            print(scenario, json.dumps(compare(pair['a15'],pair['a17'])))
