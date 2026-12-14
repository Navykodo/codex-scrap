import subprocess,os,pathlib,time,requests,concurrent.futures,sys,threading
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent/'build')
t=threading.local()
def fetch(a):
 url,folder=a
 if not url.startswith('https://repo.chimera-linux.org/current/'): raise ValueError(url)
 name=url.rsplit('/',1)[-1]
 path=Path(folder)/name
 if path.exists():return True
 tmp=path.with_suffix('.pending')
 if not hasattr(t,'conn'): t.conn=requests.Session()
 for n in range(6):
  try:
   with t.conn.get(url,stream=True,timeout=(12,85)) as r:
    r.raise_for_status()
    with tmp.open('wb') as f:
     for b in r.iter_content(524288):f.write(b)
   v=subprocess.run(['bin/apk','--keys-dir',str(Path('bootstrap/etc/apk/keys').resolve()),'verify',str(tmp)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   if v.returncode:raise ValueError(v.stdout[:150])
   tmp.rename(path);return True
  except Exception as e:
   if n==0:print('Retrying',name,str(e)[:140],flush=True)
   if n==5:print('FAILED',name,str(e)[:140],flush=True);return False
   time.sleep(min(n+1,4))
a=[(u,d) for fn,d in [('fw-urls','firmware'),('urls','pkg')] for u in Path(fn).read_text().splitlines()]
with concurrent.futures.ThreadPoolExecutor(10) as pool:
 fs=[pool.submit(fetch,u) for u in a]
 for n,f in enumerate(concurrent.futures.as_completed(fs)):
  if n%40==0:print('finished',n,'/',len(fs),flush=True)
 sys.exit(not all(f.result() for f in fs))
