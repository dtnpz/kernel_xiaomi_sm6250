import hashlib
import io
import json
import unittest
import zipfile
from unittest.mock import patch

import evidence as e


def fixture(kind='framework', extra=None, change=None, corrupt=None, manifest_text=None):
    block = bytearray(4096)
    block[1024:1028] = bytes.fromhex('e2e1f5e0')
    block[1036] = 12
    block[1060] = 1
    files = {k:bytes(block) for k in e.NAMES[kind]}
    if kind == 'kernel':
        files = {'Image.gz':bytes.fromhex('1f8b08')+bytes(20),
                 'joyeuse.dtb':bytes.fromhex('d00dfeed00000028')+bytes(32)}
    if corrupt:
        corrupt(files)
    data = {k:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for k,v in files.items()}
    obj = dict(files=data, kind=kind, device='joyeuse')
    if change:
        change(obj)
    result = io.BytesIO()
    with zipfile.ZipFile(result,'w') as z:
        z.writestr('manifest.json',manifest_text or json.dumps(obj))
        for k,v in files.items():
            z.writestr(k,v)
        if extra:
            z.writestr(extra,b'inert')
    result.seek(0)
    return result


class Policy(unittest.TestCase):
    def reject(self, **kwargs):
        source = fixture(**kwargs)
        with self.assertRaises(ValueError):
            e.inspect_stream(source)

    def test_read_only(self):
        for kind in e.NAMES:
            src = fixture(kind)
            before = src.getvalue()
            with patch('builtins.open',side_effect=AssertionError), patch('subprocess.Popen',side_effect=AssertionError), patch('os.system',side_effect=AssertionError):
                report = e.inspect_stream(src)
            self.assertFalse(report['installation_allowed'])
            self.assertEqual(before,src.getvalue())

    def test_aliases(self):
        for entry in ('../system.img','/system.img','SYSTEM.IMG','./system.img','system.img/','by-name/system','META-INF/com/google/android/update-binary'):
            self.reject(extra=entry)
        self.reject(change=lambda m:m.update(device='miatoll'))
        self.reject(change=lambda m:m.update(kind='ota'))
        self.reject(manifest_text='{"device":"wrong","device":"joyeuse"}')
        with self.assertRaises(ValueError):
            e.unique([('device','a'),('device','b')])

    def test_unknown_mapping(self):
        self.reject(change=lambda m:m['files']['system.img'].update(target='super'))
        self.reject(change=lambda m:m.update(commands=[]))
        self.reject(change=lambda m:m['files'].pop('mi_ext.img'))
