"""Static framework inventory. This cannot certify a radio implementation."""
import csv
from pathlib import Path
import re

groups = {'config':'Config','voice':'Voice','data':'Data','messaging':'Messaging',
          'modem':'Modem','network':'Network','sim':'Sim','ims':'Ims'}
levels = {'7','8','202404','202504','202604'}

def check(rows):
    for level in levels:
        matrix = 'compatibility_matrix.'+level+'.xml'
        for group, suffix in groups.items():
            if level=='7' and group=='ims':
                continue
            records = [r for r in rows if r['matrix']==matrix and r['format']=='aidl'
                       and r['package']=='android.hardware.radio.'+group
                       and r['interface']=='IRadio'+suffix]
            expected = {'instance=default'} if group=='config' else {'instance=slot1','instance=slot2'}
            if not any(expected <= set(r['instances'].split(',')) for r in records):
                raise ValueError((level,group,'missing required fixture slots'))
    print('::notice::Dual-slot declaration test passed for five matrices. No device or runtime test.')

def freeze(base,rows):
    for group,suffix in groups.items():
        package = 'android.hardware.radio.'+group
        numeric = set()
        for row in rows:
            if row['format']=='aidl' and row['package']==package and row['version']!='unspecified':
                bounds = list(map(int,row['version'].split('-')))
                numeric.update(range(bounds[0],bounds[-1]+1))
        for ver in sorted(numeric):
            folder = base/package/str(ver)/'android/hardware/radio'/group
            for kind in ('','Response','Indication'):
                name = 'IRadio'+suffix+kind
                source = (folder/(name+'.aidl')).read_text()
                methods = sorted(set(re.findall(r'\bvoid\s+(\w+)\s*\(',source)))
                if not methods:
                    raise ValueError(name)
                print('RADIO_API',group,ver,name,','.join(methods))

if __name__=='__main__':
    rows=[]
    for file in ['legacy.csv','dated.csv']:
        with open(file) as f:
            rows.extend(csv.DictReader(f,delimiter=';'))
    check(rows)
    for target in ('IRadioSim','IRadioConfig','IRadioData','IRadioVoice'):
        broken = [dict(r) for r in rows]
        for row in broken:
            if row['interface']==target:
                row['instances']='instance=slot1'
        try:
            check(broken)
        except ValueError:
            continue
        raise AssertionError('Incomplete fixture passed')
    freeze(Path('api'),rows)
