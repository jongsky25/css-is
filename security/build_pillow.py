"""Build only ImageMath in the pinned builder, never on the application host."""
import argparse
from pathlib import Path
import subprocess
import sysconfig
import tarfile
import tempfile
from urllib.request import urlretrieve

from pillow_backport import SOURCE, PATCH, MODULE, TESTS, BINARY, require_hash

URL = ('https://files.pythonhosted.org/packages/ce/a4/'
       '9cc30690a394a8305e8be4c9036aa16d0dfddadd09079860b582f562496d/pillow-13.0.0.tar.gz')
DIFF = Path(__file__).resolve().with_name('pillow.patch')
TEST = 'Tests/test_imagemath_lambda_eval.py'


def build(output, archive=None):
    require_hash(DIFF, PATCH)
    with tempfile.TemporaryDirectory() as work:
        if archive is None:
            archive = Path(work) / 'pillow.tar.gz'
            urlretrieve(URL, archive)
        require_hash(archive, SOURCE)
        names = ['src/_imagingmath.c', TEST] + [
            'src/libImaging/' + header + '.h'
            for header in ('Imaging', 'ImPlatform', 'Mode', 'Arrow', 'ImagingUtils')
        ]
        with tarfile.open(archive, 'r:gz') as files:
            # Read only the fixed list of paths, in archive order.
            members = [files.getmember('pillow-13.0.0/' + name) for name in names]
            for member in sorted(members, key=lambda item: item.offset):
                target = Path(work) / member.name.split('/', 1)[1]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(files.extractfile(member).read())
        subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', DIFF], cwd=work, check=True)
        require_hash(Path(work) / 'src/_imagingmath.c', MODULE)
        require_hash(Path(work) / TEST, TESTS)
        binary = Path(work) / 'imagemath.so'
        subprocess.run(['gcc', '-shared', '-fPIC', '-O2', '-fstack-protector-strong',
                        '-D_FORTIFY_SOURCE=2', '-Wl,-z,relro,-z,now', '-I' + sysconfig.get_path('include'),
                        'src/_imagingmath.c', '-lm', '-o', binary], cwd=work, check=True)
        require_hash(binary, BINARY)
        output.mkdir(parents=True, exist_ok=True)
        (output / binary.name).write_bytes(binary.read_bytes())
        (output / Path(TEST).name).write_bytes((Path(work) / TEST).read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    build(args.output, args.archive)
