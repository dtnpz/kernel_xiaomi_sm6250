"""Reassemble verified userspace images one at a time, never mount or flash."""
import bz2
import hashlib
import lzma
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

def measure(file, start, part, name, block, fields, notice):
    if name != 'system':
        return 0
    info = dict(fields(dict(fields(part))[7]))
    image = Path('part.img')
    with image.open('w+b') as dest:
        dest.truncate(info[1])
        for key, raw in fields(part):
            if key != 8:
                continue
            op = dict(fields(raw))
            if op[1] in (6,7):
                continue  # sparse zero or discard, verified by final digest
            file.seek(start+op.get(2,0))
            data = file.read(op[3])
            if hashlib.sha256(data).digest() != op[8]:
                raise ValueError('Payload operation mismatch')
            if op[1] == 14:
                data = subprocess.check_output(['zstd','-dc'], input=data)
            else:
                data = {0:lambda b:b,1:bz2.decompress,8:lzma.decompress}[op[1]](data)
            pos = 0
            for k,v in fields(raw):
                if k == 6:
                    extent = dict(fields(v))
                    size = extent[2]*block
                    dest.seek(extent.get(1,0)*block)
                    dest.write(data[pos:pos+size])
                    pos += size
            if pos != len(data):
                raise ValueError('Extent size mismatch')
        dest.seek(0)
        if hashlib.file_digest(dest,'sha256').digest()!=info[2]:
            raise ValueError('Reconstructed partition hash mismatch')
    tool = 'tools/dump/dump.erofs'
    stats = subprocess.check_output([tool, '-S', image],text=True)
    size = int(re.search(r'total original file size:\s+(\d+)', stats)[1])
    notice(f'{name} image verified, original file bytes={size}')
    if name == 'system':
        rows = []
        for root in ['/system/etc/vintf','/etc/vintf']:
            result = subprocess.run([tool,'--ls','--path='+root,image],capture_output=True,text=True)
            if result.returncode:
                continue
            for xml in sorted(set(re.findall(r'compatibility_matrix(?:\.\d+)?\.xml',result.stdout))):
                text = subprocess.check_output([tool,'--cat','--path='+root+'/'+xml,image])
                for hal in ET.fromstring(text).findall('hal'):
                    package = hal.findtext('name','')
                    if not package.startswith(('android.hardware.radio','android.hardware.telephony','android.hardware.secure_element')):
                        continue
                    version = ','.join(v.text or '?' for v in hal.findall('version')) or 'unspecified'
                    optional = hal.get('optional','unspecified')
                    for iface in hal.findall('interface') or [ET.Element('interface')]:
                        ids = ','.join(x.tag+'='+str(x.text) for x in iface if x.tag in ('instance','regex-instance')) or 'unspecified'
                        rows.append([xml,package,hal.get('format','unspecified'),version,optional,iface.findtext('name','unspecified'),ids])
                versions = sorted(set(k.get('version','?') for k in ET.fromstring(text).findall('kernel')))
                notice(f'{xml} kernel declarations={versions}')
            break
        if not rows:
            raise ValueError('No radio declarations found, review matrix paths')
        import os
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
            print('|Matrix|Package|Format|Versions|Optional attribute|Interface|Instances|', file=out)
            print('|---|---|---|---|---|---|---|', file=out)
            for row in rows:
                print('RADIO_ROW', *row, sep=';')
                print('|'+'|'.join(x.replace('|','&#124;') for x in row)+'|',file=out)
    image.unlink()
    return size