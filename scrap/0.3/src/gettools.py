import requests, hashlib, subprocess, sys, os, concurrent.futures, pathlib
os.chdir(pathlib.Path(__file__).resolve().parent.parent/'build')
def deb(name):
 info=subprocess.check_output(['apt-cache','show',name],text=True)
 if not info: return None
 for block in info.split('\n\n')[:3]:
  d=dict(x.split(': ',1) for x in block.splitlines() if x and x[0]!=' ' and ': ' in x)
  if 'Filename' not in d:continue
  for mirror in ['https://mirrors.aliyun.com/ubuntu/', 'https://archive.ubuntu.com/ubuntu/', 'https://mirrors.ustc.edu.cn/ubuntu/']:
   try:
    response=requests.get(mirror+d['Filename'],timeout=(5,22))
    if response.status_code!=200:continue
    if hashlib.sha256(response.content).hexdigest()!=d['SHA256']:continue
    file=pathlib.Path('vm',name+'.deb');file.write_bytes(response.content)
    print('verified',name,len(response.content),d['Version'],flush=True)
    return str(file)
   except Exception: pass
 print('not found',name,flush=True)
with concurrent.futures.ThreadPoolExecutor(7) as pool:
 for f in pool.map(deb,sys.argv[1:]):
  if f: subprocess.run(['dpkg-deb','--extract',f,'vm'],check=True)
