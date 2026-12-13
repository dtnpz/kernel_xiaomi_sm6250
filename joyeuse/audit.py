"""Read-only reference audit. A pass never implies migration safety."""
import hashlib
import json
from pathlib import Path
import re
import sys


def board(text):
    for name, expected in [('msm-id', [443, 0]), ('board-id', [0x50022, 1])]:
        rows = re.findall(r'qcom,' + name + r'\s*=\s*<([^>]+)>', text)
        if len(rows) != 1 or [int(x, 0) for x in rows[0].split()] != expected:
            raise ValueError('Unexpected Joyeuse ' + name)


def config(text):
    return dict(re.findall(r'^CONFIG_(\w+)=(y|m)$', text, re.M))


def compare(cfg, donor):
    if donor is None:
        return ['Missing verified HyperOS 4 donor metadata']
    if not donor['build'].strip() or not re.fullmatch('[0-9a-f]{64}', donor['sha256']):
        raise ValueError('Invalid donor identity')
    issues = []
    for part in ('system', 'system_ext', 'product', 'mi_ext'):
        fs = donor['filesystems'][part]
        if fs not in ('ext4', 'erofs'):
            issues.append(f'{part} filesystem unknown')
        elif cfg.get(fs.upper() + '_FS') != 'y':
            issues.append(f'{part} requires {fs} at first mount. Check modules or repack.')
    return issues


def test():
    ok = 'qcom,msm-id = <443 0x0>; qcom,board-id = <0x50022 1>;'
    board(ok)
    for bad in ('', ok.replace('443', '444'), ok.replace('50022', '50021')):
        try:
            board(bad)
        except ValueError:
            continue
        raise AssertionError('Unexpected device accepted')
    cfg = config('CONFIG_EXT4_FS=y\nCONFIG_EROFS_FS=m\n# CONFIG_F2FS_FS is not set')
    assert cfg == {'EXT4_FS': 'y', 'EROFS_FS': 'm'}
    parts = dict.fromkeys(('system', 'system_ext', 'product', 'mi_ext'), 'ext4')
    donor = {'filesystems': parts, 'sha256': 'a' * 64, 'build': 'fixture'}
    assert compare(cfg, None) and not compare(cfg, donor)
    parts['product'] = 'erofs'
    assert len(compare(cfg, donor)) == 1
    parts['system'] = 'unknown'
    assert len(compare(cfg, donor)) == 2


def main():
    data = json.loads(Path('inputs.json').read_text())
    raw = Path('REV187.config').read_bytes()
    if hashlib.sha256(raw).hexdigest() != data['config_sha256']:
        raise ValueError('Release config digest mismatch')
    board(Path('joyeuse-atoll-ab-idp-overlay.dts').read_text())
    cfg = config(raw.decode())
    print('# Joyeuse HyperOS 4 preflight')
    print('Gxter run 20 reference only. Board IDs and config digest verified.\n')
    print('| Kernel option | Release config |\n|---|---|')
    keys = ('EXT4_FS F2FS_FS EROFS_FS BLK_DEV_DM DM_VERITY DM_CRYPT FS_ENCRYPTION '
            'SCSI_UFS_QCOM SCSI_UFS_CRYPTO SCSI_UFS_CRYPTO_QTI NFC_NQ '
            'FINGERPRINT_FPC1020 ANDROID_BINDER_IPC BPF_SYSCALL').split()
    for key in keys:
        print('| CONFIG_{} | {} |'.format(key, cfg.get(key, 'absent or disabled')))
    issues = compare(cfg, data['donor'])
    if not data['installed_build']:
        issues.append('Installed build and vendor baseline unverified')
    issues.append('Require VINTF, partition, signing, decryption, hardware and restore tests')
    print('\n## Migration blocked')
    for issue in issues:
        print('-', issue)
    with Path('findings.txt').open('w') as out:
        print(' '.join(k + '=' + cfg.get(k, '-') for k in keys), file=out)
        print('Migration blocked. ' + '. '.join(issues), file=out)


if __name__ == '__main__':
    test() if sys.argv[1:] == ['--self-test'] else main()
