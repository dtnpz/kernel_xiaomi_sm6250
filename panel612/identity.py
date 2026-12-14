"""Offline display evidence. No GPIO, writes, firmware loading or panel reset."""
from pathlib import Path
import re

CANDIDATES = {
    'nt36675-tianma': ('novatek,NVT-ts-spi', (20,4,22,10,2,30)),
    'ft8756-huaxing': ('focaltech,fts', (20,4,20,8,4,32)),
}
# Require exact supplier flex and assembly revision evidence before adding rows.
VERIFIED = ()
FIELDS = {'board','panel','controller','flex','revision'}

def lookup(identity, approved=VERIFIED):
    if set(identity) != FIELDS or any(not isinstance(x,str) or not x.strip() for x in identity.values()):
        return None
    if identity['board']!='joyeuse' or identity['panel'] not in CANDIDATES:
        return None
    if identity['controller'] != CANDIDATES[identity['panel']][0]:
        return None
    hits = [row for row in approved if row == identity]
    return identity['panel'] if len(hits)==1 else None

def read_mode(source):
    def val(name):
        values = re.findall('qcom,mdss-dsi-'+name+r'\s*=\s*<(\d+)>;',source)
        if len(values)!=1:
            raise ValueError(name)
        return int(values[0])
    width,height,hz,bpp = [val(k) for k in ('panel-width','panel-height','panel-framerate','bpp')]
    lanes = re.findall(r'qcom,mdss-dsi-lane-(\d+)-state;',source)
    if sorted(lanes)!=list('0123') or 'dsi_video_mode' not in source or (width,height,hz,bpp)!=(1080,2400,60,24):
        raise ValueError('Unexpected link format')
    values = tuple(val(axis+'-'+key) for axis in ('h','v') for key in ('front-porch','pulse-width','back-porch'))
    return values,(width+sum(values[:3]))*(height+sum(values[3:]))*hz

if __name__=='__main__':
    touch = Path('touchscreen.dtsi').read_text()
    for panel,(controller,expected) in CANDIDATES.items():
        mode,rate = read_mode(Path('dsi-panel-'+panel+'-fhd-video.dtsi').read_text())
        assert mode == expected and controller in touch
        print('::notice::',panel,controller,mode,'nominal pixel rate',rate)
        sample = dict(board='joyeuse',panel=panel,controller=controller,flex='fixture',revision='test')
        assert lookup(sample) is None
        assert lookup(sample,[sample])==panel
        assert lookup(sample,[sample,sample]) is None
        for key in FIELDS:
            assert lookup({**sample,key:'unknown'},[sample]) is None
            assert lookup({k:v for k,v in sample.items() if k!=key},[sample]) is None
        mismatch = {**sample,'controller':next(x for x,_ in CANDIDATES.values() if x!=controller)}
        assert lookup(mismatch,[mismatch]) is None
    print('::notice::Offline selection tests passed. No real replacement assembly approved.')
