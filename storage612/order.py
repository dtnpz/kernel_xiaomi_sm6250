"""K05 candidate early provider order. K06 must validate linked .ko dependencies."""
from graphlib import TopologicalSorter, CycleError
from pathlib import Path
import re

providers = {
    'QCOM_COMMAND_DB': [],
    'QCOM_SCM': [],
    'QCOM_RPMH': ['QCOM_COMMAND_DB'],
    'COMMON_CLK_QCOM': [],
    'QCOM_CLK_RPMH': ['COMMON_CLK_QCOM','QCOM_RPMH'],
    'REGULATOR_QCOM_RPMH': ['QCOM_RPMH','QCOM_COMMAND_DB'],
    'SC_GCC_7180': ['COMMON_CLK_QCOM','QCOM_CLK_RPMH'],
    'PINCTRL_MSM': ['QCOM_SCM'],
    'PINCTRL_SC7180': ['PINCTRL_MSM'],
    'INTERCONNECT_QCOM_BCM_VOTER': ['QCOM_COMMAND_DB','QCOM_RPMH'],
    'INTERCONNECT_QCOM_RPMH': ['INTERCONNECT_QCOM_BCM_VOTER'],
    'INTERCONNECT_QCOM_SC7180': ['INTERCONNECT_QCOM_RPMH'],
    'ARM_SMMU': ['QCOM_SCM'],
    'QCOM_INLINE_CRYPTO_ENGINE': ['SC_GCC_7180','QCOM_SCM'],
    'PHY_QCOM_QMP_UFS': ['REGULATOR_QCOM_RPMH','SC_GCC_7180'],
    'SCSI_UFS_QCOM': ['SCSI_UFSHCD_PLATFORM','SCSI_UFS_CRYPTO',
        'PHY_QCOM_QMP_UFS','QCOM_INLINE_CRYPTO_ENGINE','ARM_SMMU',
        'PINCTRL_SC7180','INTERCONNECT_QCOM_SC7180'],
    'SCSI_UFSHCD_PLATFORM': ['SCSI_UFSHCD'],
    'SCSI_UFSHCD': [],
    'SCSI_UFS_CRYPTO': ['SCSI_UFSHCD'],
}

def order(graph,cfg):
    missing = {v for deps in graph.values() for v in deps} - graph.keys()
    if missing:
        raise KeyError(sorted(missing))
    disabled = [v for v in graph if cfg.get(v) not in ('y','m')]
    if disabled:
        raise ValueError(disabled)
    return list(TopologicalSorter(graph).static_order())

def check():
    for graph,cfg,exception in [
        ({'host':['missing']},{'host':'m'}, KeyError),
        ({'host':[]},{}, ValueError),
        ({'host':['phy'],'phy':['host']},{'host':'m','phy':'m'}, CycleError)]:
        try:
            order(graph,cfg)
        except exception:
            continue
        raise AssertionError('Invalid dependency graph accepted')
    cfg = dict(re.findall(r'^CONFIG_(\w+)=(\w+)$',Path('vendor/.config').read_text(),re.M))
    result = order(providers,cfg)
    for flag,label in [('y','Built in'),('m','Proposed module provider order')]:
        print('::notice::'+label+' '+' -> '.join(v for v in result if cfg[v]==flag))
    print('The host provides a PHY reset during probe. That reverse DT reference is not a module import. Verify probe sequencing separately.')

if __name__ == '__main__':
    check()
