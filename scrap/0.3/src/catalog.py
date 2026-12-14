"""Index every installed origin. Historical repo moves are resolved at the package commit."""
from pathlib import Path
import csv,os,subprocess as sp,hashlib,re
root=Path(__file__).resolve().parents[1]
os.chdir(root)
release=root/'release'
audit=release/'audit'
db=root/'build/source/cports.git'
git=['git','--git-dir',db]
if not db.exists():
    sp.run(['git','clone','--bare','--single-branch','--no-tags','https://github.com/chimera-linux/cports.git',db],check=True)
rows=list(csv.DictReader((audit/'packages.tsv').open(),delimiter='\t'))
origins={}
for pkg in rows:
    origins.setdefault(pkg['origin'],[]).append(pkg)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
recipes=release/'recipes'
upstream=recipes/'upstream'
upstream.mkdir(exist_ok=True)
local={
'linux-g15':'overlay/cports/main/linux-g15/template.py',
'intel-media-driver':'overlay/cports/main/intel-media-driver/template.py',
'mesa':'overlay/graphics/main/mesa/template.py',
'pipewire':'overlay/desktop/main/pipewire/template.py',
'thunar':'overlay/desktop/user/thunar/template.py',
'firmware-g15':'src/firmware-template.py'}
for folder in (recipes/'src/ports').glob('*/*'):
    local[folder.name]=str((folder/'template.py').relative_to(recipes))
with (audit/'source-index.tsv').open('w') as f:
    out=csv.writer(f,delimiter='\t',lineterminator='\n')
    out.writerow(['origin','packages','project','recipe_path','recipe_sha256','cports_recipe','commit'])
    for origin,members in sorted(origins.items()):
        assert re.fullmatch(r'[A-Za-z0-9+._-]+',origin)
        entry=members[0]
        if origin in local:
            assert all(p['source_apk']=='local cports' for p in members)
            path=recipes/local[origin]
            link='SCRAP'; commit='local'
        else:
            commit=entry['cports_commit']
            assert re.fullmatch('[0-9a-f]{40}',commit)
            assert all(p['cports_commit']==commit and p['source_apk']!='local cports' for p in members)
            dest=upstream/origin
            dest.mkdir(exist_ok=True)
            path=dest/'template.py'
            for repo in dict.fromkeys([entry['source_apk'].split('/')[-3],'main','user','contrib','core']):
                rel=f'{repo}/{origin}/template.py'
                blob=sp.run([*git,'show',commit+':'+rel],stdout=sp.PIPE,stderr=sp.DEVNULL)
                if blob.returncode==0:
                    path.write_bytes(blob.stdout)
                    link=f'https://github.com/chimera-linux/cports/blob/{commit}/{rel}'
                    break
            else:raise RuntimeError(origin)
        out.writerow([origin,','.join(d['package'] for d in members),entry['project'],str(path),sha(path),link,commit])
print(len(rows),'APKs =>',len(origins),'origins,',len(local),'custom and',len(origins)-len(local),'upstream recipes at recorded revisions')
