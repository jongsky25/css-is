"""Install and independently identify the short-lived Pillow 13.0.0 backport."""
import argparse
import base64
import csv
from hashlib import sha256
from importlib import metadata
import io
import json
from pathlib import Path
import platform
import sys
import sysconfig

SOURCE = 'cdcd1ba258178f7356d74170c9a81ba4eab6a5d55748bc402a5a2a6fe6be3510'
PATCH = '63994096d15e2903b3700741044ff53fedc94c922caa2ce7c170fe3f95284184'
MODULE = 'd697d3af7939a965bd9d1d8778b4e5a65d9393cbaa9b74f8146e1f6a3de7d1dc'
TESTS = '8290812cf8b36c3bd5dea0fb49f0768d475a9d24627d85e8c9c4dc591ef450d3'
STOCK = '96ae71e30d176fbf291607d873add7628b7de4a58f57358489a9036b5ff20e11'
BINARY = '4bf90bef91efc0379bc57f6b2690a058a414a9b97124aba610330f6d0f582b36'
UPSTREAM = 'f1d7ae17507a9131ee5f7599dd045a6ef4d40e08'
CVE = 'CVE-2026-137940'


def require_hash(path, expected):
    actual = sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f'Unexpected SHA256 for {path.name}: {actual}')
    return actual


def installed_paths():
    if (sys.implementation.name != 'cpython' or sys.version_info[:2] != (3, 11)
            or sys.platform != 'linux' or platform.machine() != 'x86_64'):
        raise ValueError('Backport requires Linux x86-64 CPython 3.11')
    dist = metadata.distribution('pillow')
    if dist.version != '13.0.0':
        raise ValueError('Retire or review the Pillow backport before changing versions')
    relative = 'PIL/_imagingmath' + sysconfig.get_config_var('EXT_SUFFIX')
    return dist.locate_file(relative), dist.locate_file('pillow-13.0.0.dist-info/RECORD')


def record_entry(module, digest):
    value = base64.urlsafe_b64encode(bytes.fromhex(digest)).decode().rstrip('=')
    return ['PIL/' + module.name, 'sha256=' + value, str(module.stat().st_size)]


def install(replacement):
    module, record = installed_paths()
    require_hash(replacement, BINARY)
    if sha256(module.read_bytes()).hexdigest() == BINARY:
        return  # Repeated workspace setup. The caller always verifies after install.
    require_hash(module, STOCK)
    rows = list(csv.reader(record.read_text().splitlines()))
    index = rows.index(record_entry(module, STOCK))
    temporary = module.with_suffix('.new')
    temporary.write_bytes(replacement.read_bytes())
    require_hash(temporary, BINARY)
    temporary.chmod(0o755)
    temporary.replace(module)
    rows[index] = record_entry(module, BINARY)
    updated = io.StringIO()
    csv.writer(updated).writerows(rows)
    record.write_text(updated.getvalue())


def verify():
    module, record = installed_paths()
    digest = require_hash(module, BINARY)
    rows = [row for row in csv.reader(record.read_text().splitlines())
            if row[0] == 'PIL/' + module.name]
    if rows != [record_entry(module, digest)]:
        raise ValueError('Pillow RECORD does not match the patched module')
    from PIL import _imagingmath
    if Path(_imagingmath.__file__).resolve() != module.resolve():
        raise ValueError('Unexpected ImageMath import path')
    return {'package': 'pillow', 'version': '13.0.0', 'fixed': CVE, 'upstream': UPSTREAM,
            'source_sha256': SOURCE, 'patch_sha256': PATCH, 'patched_c_sha256': MODULE,
            'wheel_module_sha256': STOCK, 'loaded_module_sha256': digest}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', type=Path)
    args = parser.parse_args()
    if args.install:
        install(args.install)
    print(json.dumps(verify(), indent=2))
