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

    def test_protected(self):
        for target in ('gpt','abl','xbl','bootloader','recovery','radio','modem','firmware','persist','metadata','userdata','super','boot','dtbo','vbmeta'):
            with self.subTest(target=target):
                for k in e.NAMES:
                    self.reject(kind=k, extra=target+'.img')
                    self.reject(kind=k, change=lambda m:m.update(target=target))
                    self.reject(kind=k, extra='/dev/block/by-name/'+target)

    def test_operations(self):
        for op in ('format','erase','wipe','resize','repartition','update_dynamic_partitions','run_program'):
            with self.subTest(op=op):
                self.reject(change=lambda m:m.update({op:True}))
                self.reject(change=lambda m:m['files']['system.img'].update({op:'userdata'}))

    def test_sizes_and_integrity(self):
        for size in (-1,0,True,4097,2**64):
            self.reject(change=lambda m:m['files']['system.img'].update(bytes=size))
        self.reject(change=lambda m:m['files']['system.img'].update(sha256='0'*64))
        self.reject(corrupt=lambda f:f.update({'system.img':bytes(4096)}))
        self.reject(corrupt=lambda f:f.update({'product.img':bytes(100)}))
        self.reject(kind='kernel',corrupt=lambda f:f.update({'Image.gz':bytes(5)}))
        self.reject(kind='kernel',corrupt=lambda f:f.update({'joyeuse.dtb':bytes(39)}))
        with patch.dict(e.CAP,framework=16383):
            self.reject()
        with self.assertRaises(zipfile.BadZipFile):
            e.inspect_stream(io.BytesIO(fixture().getvalue()[:-20]))
