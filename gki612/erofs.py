"""Compare sampled OTA superblocks with the built-in EROFS options."""
from pathlib import Path
import json
import re
import struct
import scan

cfg = dict(re.findall(r'^CONFIG_(\w+)=(.+)$',Path('out/.config').read_text(),re.M))
opts = ['EROFS_FS_ZIP','EROFS_FS_ZIP_LZMA','EROFS_FS_ZIP_DEFLATE','EROFS_FS_ZIP_ZSTD']
labels = ['lz4','lzma','deflate','zstd']
seen = set()
names = ['system','system_ext','product','mi_ext']
read = scan.first_block

def inspect(f, offset, part):
    name = dict(scan.fields(part))[1].decode()
    block = read(f, offset, part)
    if name not in names:
        return block
    sb = block[1024:1152]
    if sb[:4] != bytes.fromhex('e2e1f5e0') or sb[12] > 12:
        raise ValueError('Unexpected EROFS header or block size')
    incompat, union = struct.unpack_from('<IH',sb,80)
    mask = union if incompat & 2 else 1
    if mask & ~15 or incompat & ~127:
        raise ValueError(f'Unreviewed EROFS features {incompat:#x}, codecs {mask:#x}')
    modes = [i for i in range(4) if mask & (1<<i)]
    missing = [opts[i] for i in modes if cfg.get(opts[i]) != 'y']
    print(f'::notice::{name} EROFS block={1<<sb[12]} incompat={incompat:#x} codecs={[labels[i] for i in modes]} missing={missing}')
    if missing:
        raise ValueError('Missing built-in decompressor')
    seen.add(name)
    return block

scan.first_block = inspect
scan.notice = print
candidate = json.loads(Path('candidates.json').read_text())['iolite']
scan.scan(scan.fetch(candidate), candidate)
if seen != set(names):
    raise ValueError('Incomplete donor evidence')
