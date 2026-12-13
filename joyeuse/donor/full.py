"""Inspect only, on an ephemeral GitHub runner. Never execute donor code."""
import bz2
import hashlib
import json
import lzma
import os
from pathlib import Path
import struct
import subprocess
import sys
import zipfile

def notice(s):
    print('::notice::' + s)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
        print(s + '\n', file=f)

def fetch(c):
    file = Path('ota.zip')
    name = f"{c['code']}-ota_full-{c['build']}-user-17.0-{c['md5'][:10]}.zip"
    for host in ['cdnorg.d.miui.com','bigota.d.miui.com','hugeota.d.miui.com']:
        url = f"https://{host}/{c['build']}/{name}"
        result = subprocess.run(['curl','--proto','=https','-fsSL','--connect-timeout','15',
            '--speed-limit','100000','--speed-time','40','--max-time','650',
            '-o',str(file),url])
        if result.returncode:
            notice(f'{host} curl exit {result.returncode}')
            continue
        if file.stat().st_size < 4_000_000_000:
            notice(f'{host} incomplete response {file.stat().st_size} bytes')
            continue
        sha, md5 = hashlib.sha256(), hashlib.md5()
        with file.open('rb') as f:
            while chunk := f.read(8 << 20):
                sha.update(chunk)
                md5.update(chunk)
        if md5.hexdigest() != c['md5']:
            raise ValueError('OTA differs from pinned tracker MD5')
        notice(f"{c['build']} bytes={file.stat().st_size} sha256={sha.hexdigest()}")
        return file
    raise RuntimeError('No complete Xiaomi OTA available')

# Wire fields from Android update_engine/update_metadata.proto.
def fields(data):
    pos = 0
    def number():
        nonlocal pos
        n = 0
        for i in range(10):
            byte = data[pos]
            pos += 1
            n |= (byte & 127) << (7*i)
            if byte < 128:
                return n
        raise ValueError('Invalid varint')
    while pos < len(data):
        tag = number()
        wire = tag & 7
        if wire == 0:
            value = number()
        else:
            size = number() if wire == 2 else {1:8,5:4}[wire]
            if size > len(data)-pos:
                raise ValueError('Truncated protobuf')
            value = data[pos:pos+size]
            pos += size
        yield tag >> 3, value

def first_block(f, start, part):
    for k, raw in fields(part):
        if k != 8:
            continue
        ext = next(v for key,v in fields(raw) if key == 6)
        if dict(fields(ext)).get(1,0) != 0:
            continue
        op = dict(fields(raw))
        f.seek(start + op.get(2,0))
        data = f.read(op[3])
        if hashlib.sha256(data).digest() != op[8]:
            raise ValueError('Operation hash mismatch')
        if op[1] == 14:
            return subprocess.check_output(['zstd','-dc'], input=data)
        return {0:lambda b:b, 1:bz2.decompress, 8:lzma.decompress}[op[1]](data)
    raise ValueError('Missing first block')

def scan(path, c):
    with zipfile.ZipFile(path) as z, path.open('rb') as f:
        meta = z.read('META-INF/com/android/metadata').decode()
        if c['build'] not in meta or 'post-sdk-level=37' not in meta:
            raise ValueError('Unexpected Android build')
        info = z.getinfo('payload.bin')
        if info.compress_type != zipfile.ZIP_STORED:
            raise ValueError('Compressed payload')
        f.seek(info.header_offset + 26)
        f.seek(sum(struct.unpack('<HH',f.read(4))),1)
        magic, version, size, sig = struct.unpack('>4sQQI', f.read(24))
        if magic != b'CrAU' or version != 2 or size > 128 << 20:
            raise ValueError('Invalid payload header')
        manifest = f.read(size)
        start = f.tell()+sig
        parts = {dict(fields(v))[1].decode():v for k,v in fields(manifest) if k==13}
        total = 0
        for name in ['system','system_ext','product'] + [x for x in ['mi_ext','vendor','odm'] if x in parts]:
            part = parts[name]
            length = dict(fields(dict(fields(part))[7]))[1]
            header = first_block(f,start,part)
            fs = ('erofs' if header[1024:1028] == bytes.fromhex('e2e1f5e0')
                  else 'ext4' if header[1080:1082] == b'\x53\xef' else 'unknown')
            notice(f'{name} {fs} {length} bytes')
            if name not in ('vendor','odm'):
                total += length
            if fs == 'unknown':
                raise ValueError('Unknown filesystem')
        notice(f'Userspace before conversion {total} bytes excluding vendor and odm')

if __name__ == '__main__':
    candidate = json.loads(Path('candidates.json').read_text())[sys.argv[1]]
    scan(fetch(candidate), candidate)
