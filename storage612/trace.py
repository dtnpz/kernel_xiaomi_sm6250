"""Trace the actual Joyeuse DTB. Resource edges are not module load order."""
from pathlib import Path
import re
import subprocess
import sys

dtb = Path('out/arch/arm64/boot/dts/qcom/sm7125-xiaomi-joyeuse.dtb')
tree = subprocess.check_output(['dtc','-q','-q','-q','-I','dtb','-O','dts',dtb],text=True)
nodes = {}
path = []
for line in tree.splitlines():
    s = line.strip()
    if s.endswith(' {'):
        path.append(s[:-2])
        key = '/'+'/'.join(path[1:])
        nodes[key] = {}
    elif s == '};':
        path.pop()
    elif ' = ' in s and path:
        k,v = s[:-1].split(' = ',1)
        nodes['/'+'/'.join(path[1:])][k] = v

def cells(v):
    return [int(x,0) for x in v.strip('<>').split()]

def by_suffix(s):
    found = [n for n in nodes if n.endswith('/'+s)]
    if len(found)!=1:
        raise ValueError((s,found))
    return found[0]

refs = {cells(p['phandle'])[0]:n for n,p in nodes.items() if 'phandle' in p}
cfg = dict(re.findall(r'^CONFIG_(\w+)=(\w+)$',Path('vendor/.config').read_text(),re.M))
drivers = {
    'sc7180-ufshc':'SCSI_UFS_QCOM', 'sc7180-qmp-ufs-phy':'PHY_QCOM_QMP_UFS',
    'sc7180-inline-crypto-engine':'QCOM_INLINE_CRYPTO_ENGINE',
    'gcc-sc7180':'SC_GCC_7180', 'sc7180-pinctrl':'PINCTRL_SC7180',
    'sc7180-smmu-500':'ARM_SMMU', 'rpmh-rsc':'QCOM_RPMH',
    'cmd-db':'QCOM_COMMAND_DB', 'sc7180-rpmh-clk':'QCOM_CLK_RPMH',
    'pm6150-rpmh-regulators':'REGULATOR_QCOM_RPMH',
    'pm6150l-rpmh-regulators':'REGULATOR_QCOM_RPMH',
    **{'sc7180-'+s:'INTERCONNECT_QCOM_SC7180' for s in
       ['aggre1-noc','mc-virt','gem-noc','config-noc']},
}
observed = {}
def provider(n):
    while n:
        desc = nodes[n]
        if desc.get('status','"okay"') not in ('"ok"','"okay"'):
            raise ValueError('Disabled '+n)
        for token in drivers:
            if '"qcom,'+token+'"' in desc.get('compatible','').replace('\\0','"'):
                observed[token] = drivers[token]
                return token
        n = n.rpartition('/')[0]
    raise ValueError('Unmapped provider')

def links(n, prop, count):
    words = cells(nodes[n][prop])
    targets = []
    while words:
        target = refs[words.pop(0)]
        size = cells(nodes[target][count])[0] if count else 0
        if len(words)<size:
            raise ValueError('Bad specifier '+prop)
        words = words[size:]
        targets.append(target)
    return targets

host = by_suffix('ufshc@1d84000')
phy = by_suffix('phy@1d87000')
ice = by_suffix('crypto@1d90000')
if links(host,'phys','#phy-cells') != [phy] or links(host,'qcom,ice',None) != [ice]:
    raise ValueError('UFS endpoint mismatch')
if links(phy,'resets','#reset-cells') != [host]:
    raise ValueError('Review UFS PHY reset provider')
for n, supplies in [(host,{'vcc':'ldo19','vccq2':'ldo12'}),
                    (phy,{'vdda-phy':'ldo4','vdda-pll':'ldo3'}),(ice,{})]:
    src = provider(n)
    for pin,expected in supplies.items():
        target, = links(n,pin+'-supply',None)
        pmic = provider(target)
        if (pmic,target.split('/')[-1]) != ('pm6150l-rpmh-regulators' if expected=='ldo3' else 'pm6150-rpmh-regulators',expected):
            raise ValueError((pin,pmic,target))
        print(src,pin,pmic,expected)
    for name,kind in [('clocks','clock'),('power-domains','power-domain'),
                      ('resets','reset'),('reset-gpios','gpio'),('iommus','iommu'),
                      ('interconnects','interconnect')]:
        if name in nodes[n]:
            print(src,name,[provider(t) for t in links(n,name,'#'+kind+'-cells')])
for n in nodes:
    if nodes[n].get('compatible') in ['"qcom,rpmh-rsc"','"qcom,cmd-db"']:
        provider(n)
missing = set(drivers)-set(observed)
if missing:
    raise ValueError('Missing expected DT nodes '+str(missing))
print('::notice::K05.1 PM6150 L19/L12 host, PM6150 L4 and PM6150L L3 PHY verified')
print('::notice::K05.2 '+' '.join(k+'='+cfg.get(k,'absent') for k in sorted(set(observed.values()))))
gaps = [k for k in sorted(set(observed.values())) if cfg.get(k) not in ('y','m')]
for key in ['ARM_SMMU_QCOM','QCOM_SCM','INTERCONNECT_QCOM_BCM_VOTER','INTERCONNECT_QCOM_RPMH']:
    if cfg.get(key) not in ('y','m'):
        gaps.append(key)
if gaps:
    sys.exit('Unconfigured providers '+str(gaps))
