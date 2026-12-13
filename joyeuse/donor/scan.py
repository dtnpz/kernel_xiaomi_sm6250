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

import io

class Remote(io.RawIOBase):
    def __init__(self, url, size):
        self.url, self.size, self.pos = url, size, 0
        self.base, self.buf = 0, b''

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0,self.pos,self.size)[whence]+offset
        if self.pos < 0:
            raise ValueError('negative position')
        return self.pos

    def read(self, n=-1):
        start = self.pos
        end = self.size if n < 0 else min(start+n, self.size)
        if start >= end:
            return b''
        if not (self.base <= start and end <= self.base + len(self.buf)):
            top = min(self.size, max(end, start+65536))
            if top-start > 128 << 20:
                raise ValueError('unexpected range size')
            seq = f'{start}-{top-1}'
            buf = subprocess.check_output(['curl','--proto','=https','-fsSL','--retry','2',
                '--max-time','150','--max-filesize',str(top-start),'-D',f'headers-{start}',
                '--range',seq,self.url])
            if len(buf)!=top-start or f'content-range: bytes {seq}/{self.size}' not in Path(f'headers-{start}').read_text().lower():
                raise ValueError('CDN returned the wrong range')
            self.base, self.buf = start, buf
        self.pos = end
        return self.buf[start-self.base:end-self.base]

def fetch(c):
    name = f"{c['code']}-ota_full-{c['build']}-user-17.0-{c['md5'][:10]}.zip"

    return Remote(f"https://cdnorg.d.miui.com/{c['build']}/{name}",c['bytes'])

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
    with zipfile.ZipFile(path) as z, path as f:
        meta = z.read('META-INF/com/android/metadata').decode()
        notice('OTA '+ ' '.join(x for x in meta.splitlines() if x.startswith(('post-sdk-level=', 'pre-device=', 'post-build-incremental='))))
        if 'pre-device='+c['code'].split('_')[0] not in meta.splitlines() or 'post-sdk-level=37' not in meta.splitlines():
            raise ValueError('Unexpected Android build')
        if c['build'] not in meta and isinstance(path, Remote):
            notice('Marketing build not present in OTA metadata. Require full archive digest before selecting.')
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
        total = original = 0
        for name in ['system','system_ext','product'] + [x for x in ['mi_ext','vendor','odm'] if x in parts]:
            part = parts[name]
            length = dict(fields(dict(fields(part))[7]))[1]
            header = first_block(f,start,part)
            fs = ('erofs' if header[1024:1028] == bytes.fromhex('e2e1f5e0')
                  else 'ext4' if header[1080:1082] == b'\x53\xef' else 'unknown')
            notice(f'{name} {fs} {length} bytes')
            if name not in ('vendor','odm'):
                total += length
                if not isinstance(path, Remote):
                    from measure import measure
                    original += measure(f,start,part,name,dict(fields(manifest)).get(3,4096),fields,notice)
            if fs == 'unknown':
                raise ValueError('Unknown filesystem')
        if original:
            notice(f'EROFS original file byte sum {original} (not EXT4 allocated size)')
        notice(f'Userspace before conversion {total} bytes excluding vendor and odm')

if __name__ == '__main__':
    candidate = json.loads(Path('candidates.json').read_text())[sys.argv[1]]
    notice('Range inspection only. Whole archive digest pending.')
    scan(fetch(candidate), candidate)
