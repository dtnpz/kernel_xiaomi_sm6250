"""In-memory report only. Never extract, execute or install."""
import hashlib
import json
import re
import stat
import zipfile

NAMES = {
    'framework': {'system.img', 'product.img', 'system_ext.img', 'mi_ext.img'},
    'kernel': {'Image.gz', 'joyeuse.dtb'},
}
CAP = {'framework': 8 * 1024**3, 'kernel': 128 * 1024**2}


def require(ok):
    if not ok:
        raise ValueError('Unsupported or inconsistent evidence')


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def check_header(name, data, size):
    if name.endswith('.img'):
        sb = data[1024:1152]
        require(size >= 4096 and size % 4096 == 0 and len(sb) == 128)
        require(sb[:4] == bytes.fromhex('e2e1f5e0') and sb[12] == 12)
        require(0 < int.from_bytes(sb[36:40], 'little') <= size // 4096)
    elif name == 'Image.gz':
        require(size >= 18 and data[:3] == bytes.fromhex('1f8b08'))
    else:
        require(size >= 40 and data[:4] == bytes.fromhex('d00dfeed'))
        require(int.from_bytes(data[4:8], 'big') == size)


def inspect_stream(stream):
    with zipfile.ZipFile(stream, 'r') as z:
        entries = z.infolist()
        names = set(z.namelist())
        require(len(entries) == len(names) and 'manifest.json' in names)
        for item in entries:
            require(item.orig_filename == item.filename)
            require(item.compress_type == zipfile.ZIP_STORED)
            require(item.compress_size == item.file_size and not item.flag_bits & 1)
            require(stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG))
        require(z.getinfo('manifest.json').file_size <= 16384)
        manifest = json.loads(z.read('manifest.json').decode('utf8'), object_pairs_hook=unique)
        require(type(manifest) is dict and set(manifest) == {'device','kind','files'})
        kind, files = manifest['kind'], manifest['files']
        require(manifest['device'] == 'joyeuse' and type(kind) is str and kind in NAMES)
        require(type(files) is dict and set(files) == NAMES[kind] == names - {'manifest.json'})
        total = 0
        for name in sorted(files):
            meta = files[name]
            require(type(meta) is dict and set(meta) == {'bytes','sha256'})
            size = meta['bytes']
            require(type(size) is int and 0 < size == z.getinfo(name).file_size)
            total += size
            require(total <= CAP[kind])
            require(type(meta['sha256']) is str and re.fullmatch('[0-9a-f]{64}', meta['sha256']))
            with z.open(name) as f:
                header = f.read(4096)
                check_header(name, header, size)
                digest = hashlib.sha256(header)
                while block := f.read(1024 * 1024):
                    digest.update(block)
                require(digest.hexdigest() == meta['sha256'])
        return {'kind':kind, 'reviewed_bytes':total, 'installation_allowed':False}
