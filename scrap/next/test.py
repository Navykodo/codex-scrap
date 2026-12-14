"""Check the published tree and exercise failure paths without a network or root."""
from pathlib import Path
import argparse
import csv
import sys
import tempfile
import tarfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here / 'src/sourcekit'))
from check import verify_folder
from collect import copy_public
from pack import plan, require, sha, table

parser = argparse.ArgumentParser()
parser.add_argument('--media', type=Path)
args = parser.parse_args()
tree = here.parent / '0.3'
rows, pins = plan()
origins = table(tree / 'audit/source-index.tsv')
packages = table(tree / 'audit/packages.tsv')
require(len(origins) == 398 and len(packages) == 737, 'frozen 0.3 package count')
require({(x['package'],x['origin']) for x in packages} ==
        {(p,r['origin']) for r in origins for p in r['packages'].split(',')}, 'package coverage')
for r in origins + table(tree / 'audit/bootstrap.tsv'):
    require(sha(tree / r['recipe_path']) == pins[r['origin']]['recipe'], r['origin'])
with (here.parent / 'archives/ranges.tsv').open() as f:
    ranges = {h: (int(start),int(length)) for h,start,length in csv.reader(f, delimiter='\t')}
require(set(ranges) == {r['sha256'] for r in rows}, 'incomplete release index')
with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    (tmp / 'desktop.pub').write_text('test')
    for check in (lambda: verify_folder(tmp), lambda: copy_public(tmp / 'desktop.pub', tmp / 'out')):
        try:
            check()
        except ValueError:
            continue
        raise RuntimeError('failed to reject incomplete or private input')
if args.media:
    verify_folder(args.media)
    for name in sorted({r['bundle'] for r in rows}):
        with tarfile.open(args.media / name) as archive:
            for r in rows:
                if r['bundle'] == name:
                    m = archive.getmember(r['path'])
                    require((m.offset_data, m.size) == ranges[r['sha256']], m.name)
print('Verified package mapping, recipe digests, index, incomplete media and pairing exclusion')
