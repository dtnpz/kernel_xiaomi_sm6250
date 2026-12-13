"""Android 17 userspace, ACK 6.12. This job cannot approve a device flash."""
from pathlib import Path
import re
import subprocess
import hashlib

dtb = Path('out/arch/arm64/boot/dts/qcom/sm7125-xiaomi-joyeuse.dtb')
cfg = dict(re.findall(r'^CONFIG_(\w+)=(.+)$', Path('out/.config').read_text(), re.M))
version = Path('common/Makefile').read_text()
fields = dict(re.findall(r'^(VERSION|PATCHLEVEL|SUBLEVEL) = (\d+)$',version,re.M))
release = '.'.join(fields[k] for k in ('VERSION','PATCHLEVEL','SUBLEVEL'))
if not release.startswith('6.12.'):
    raise SystemExit('Wrong kernel series')
print('::notice::ACK '+release+' DTB sha256='+hashlib.sha256(dtb.read_bytes()).hexdigest())

def prop(key, typ='i'):
    return subprocess.check_output(['fdtget','-t',typ,dtb,'/',key],text=True).strip()

if prop('qcom,msm-id') != '443 0' or prop('qcom,board-id') != '327714 1':
    raise SystemExit('Unexpected SoC or board ID')
if prop('compatible','s').split()[:2] != ['xiaomi,joyeuse','qcom,sm7125']:
    raise SystemExit('Wrong board')
print('::notice::Joyeuse SM7125 443, board 0x50022/1 verified')
for group in ['EROFS_FS EROFS_FS_ZIP EROFS_FS_ZIP_LZMA EROFS_FS_ZIP_DEFLATE EROFS_FS_ZIP_ZSTD EROFS_FS_XATTR EROFS_FS_SECURITY',
              'ARM64_4K_PAGES EXT4_FS F2FS_FS FS_ENCRYPTION SCSI_UFS_CRYPTO DM_VERITY',
              'SCSI_UFS_QCOM PHY_QCOM_QMP_UFS SC_GCC_7180 PINCTRL_SC7180 QCOM_RPMH INTERCONNECT_QCOM_SC7180']:
    print('::notice::'+' '.join(k+'='+cfg.get(k,'-') for k in group.split()))
for key in ('EROFS_FS','EROFS_FS_ZIP','EROFS_FS_XATTR','EROFS_FS_SECURITY','ARM64_4K_PAGES'):
    if cfg.get(key) != 'y':
        raise SystemExit('Missing built-in '+key)
