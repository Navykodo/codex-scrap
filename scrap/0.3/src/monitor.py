from pathlib import Path
import sys,socket,time,re,os
os.chdir(Path(__file__).resolve().parents[1]/'build')
n=sys.argv[1]
s=socket.socket(socket.AF_UNIX);s.settimeout(6);s.connect(f'test/{n}.mon')
def receive():
 r=b''
 while True:
  a=s.recv(65536)
  if not a:break
  r+=a
  if r.endswith(b'(qemu) '):break
 return r.decode('utf8','replace')
def cmd(x):
 s.sendall((x+'\n').encode())
 return receive()
receive()
for arg in sys.argv[2:]:
 if arg=='view':
  from PIL import Image
  f=f'test/{n}.ppm'
  Path(f).unlink(missing_ok=True)
  res=cmd('screendump '+str(Path(f).absolute()))
  if not Path(f).is_file(): raise RuntimeError(res[-180:])
  i=Image.open(f)
  i.thumbnail((1050,760))
  i.save(f'test/{n}.png')
 elif arg.startswith('type='):
  m={' ':'spc','/':'slash','-':'minus','_':'shift-minus','=':'equal',':':'shift-semicolon',';':'semicolon',"'":'apostrophe','"':'shift-apostrophe','|':'shift-backslash','.':'dot','?':'shift-slash','&':'shift-7','(':'shift-9',')':'shift-0','@':'shift-2','+':'shift-equal','>':'shift-dot','<':'shift-comma','*':'shift-8','$':'shift-4',',':'comma','!':'shift-1','~':'shift-grave','#':'shift-3'}
  for c in arg[5:]:
   key=m.get(c,'shift-'+c.lower() if c.isupper() else c)
   cmd('sendkey '+key+' 25')
   time.sleep(.054)
  cmd("sendkey ret"); time.sleep(.32)
 elif arg.startswith('sleep='):time.sleep(float(arg[6:]))
 elif arg.startswith('cmd='):print(cmd(arg[4:]).split('\r\n',1)[-1][:1600])
 else:cmd('sendkey '+arg);time.sleep(.18)
