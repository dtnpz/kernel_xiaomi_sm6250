"""Whole archive verification. Use validated byte ranges on the hosted runner."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sys
from scan import fetch, notice, scan

def verify(c):
    src = fetch(c)
    size = c['bytes']
    chunk = 16 << 20
    p = Path('ota.zip')
    with p.open('w+b') as file:
        def copy(start):
            remote = type(src)(src.url, size)
            remote.seek(start)
            data = remote.read(min(chunk, size-start))
            if os.pwrite(file.fileno(),data,start) != len(data):
                raise IOError('Short write')
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(copy,range(0,size,chunk)))
        md5, sha = hashlib.md5(), hashlib.sha256()
        while data := file.read(8 << 20):
            md5.update(data)
            sha.update(data)
    if md5.hexdigest() != c['md5']:
        raise ValueError('OTA tracker digest mismatch')
    if sha.hexdigest() != c['sha256']:
        raise ValueError('Pinned archive SHA-256 mismatch')
    notice(f"Tracker MD5 matched {c['build']} SHA256={sha.hexdigest()}")
    scan(p.open('rb'), c)

if __name__ == '__main__':
    verify(json.loads(Path('candidates.json').read_text())[sys.argv[1]])
