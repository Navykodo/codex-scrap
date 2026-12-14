import nacl.signing, requests, hashlib, base64, concurrent.futures, pathlib, os, time
from pathlib import Path
os.chdir(Path(__file__).resolve().parent.parent/'build'/'upstream')
version = '20261103'
url = 'https://repo.chimera-linux.org/live/'+version+'/'
pkname=version+'.pub'
puburl="https://raw.githubusercontent.com/chimera-linux/cports/master/main/chimera-image-keys/files/"+pkname
def collect(a):
 name,src=a
 for i in range(3):
  try:
   r=requests.get(src,timeout=22);r.raise_for_status(); Path(name).write_bytes(r.content);return r.content
  except Exception:
   if i==2: raise
with concurrent.futures.ThreadPoolExecutor(3) as pool:
 pk,ls,msig=list(pool.map(collect,[(pkname,puburl),("sha256sums.txt",url+"sha256sums.txt"),("sha256sums.txt.minisig",url+"sha256sums.txt.minisig")]))
key=base64.b64decode(pk.splitlines()[1]); signs=msig.splitlines(); sig=base64.b64decode(signs[1])
assert sig[:2]==b'ED' and key[:2]==b'Ed' and key[2:10]==sig[2:10] and signs[2].startswith(b'trusted comment: ')
ver=nacl.signing.VerifyKey(key[10:])
ver.verify(hashlib.blake2b(ls).digest(),sig[10:]);ver.verify(sig[10:]+signs[2][len(b'trusted comment: '):],base64.b64decode(signs[3]))
print("Verified minisign signature and trusted comment",signs[2],flush=True)
check={x.split()[1]:x.split()[0] for x in ls.decode().splitlines() if x.strip()}
def getfile(name):
 print(name,check[name],flush=True)
 if Path(name).exists():
  with open(name,'rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==check[name]
  return
 tmp=Path(name+'.part')
 for i in range(6):
  off=tmp.stat().st_size if tmp.exists() else 0
  try:
   with requests.get(url+name,headers=({'Range':f'bytes={off}-'} if off else {}),stream=True,timeout=(18,115)) as r:
    print(name,r.status_code,r.headers.get("Content-Length"),r.headers.get("Content-Range"),flush=True)
    r.raise_for_status()
    if r.status_code==206: assert r.headers['Content-Range'].startswith('bytes '+str(off)+'-')
    with open(tmp,'ab' if r.status_code==206 else 'wb') as out:
     for block in r.iter_content(1024*1024):
      out.write(block)
      if out.tell()% (128*1024**2)==0: print('MiB',out.tell()//1024**2,flush=True)
   with open(tmp,'rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
   if check[name]!=digest:raise ValueError('wrong digest '+digest)
   tmp.rename(name);print('File verified',name,flush=True);return
  except Exception as e:
   print(e,flush=True)
   if i==5:raise
   time.sleep(2)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
 list(pool.map(getfile,[x for x in check if 'x86_64' in x and ('bootstrap' in x or '-base.iso' in x)]))
