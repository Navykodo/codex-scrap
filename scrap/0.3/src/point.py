"""Position the USB tablet on the QEMU display. Coordinates use the monitor preview."""
import json,os,socket,sys,time,re
from pathlib import Path
from PIL import Image
os.chdir(Path(__file__).resolve().parents[1]/'build/test')
n,x,y,*buttons=sys.argv[1:]
assert re.fullmatch('[A-Za-z0-9_-]+',n)
w,h=Image.open(n+'.png').size
s=socket.socket(socket.AF_UNIX)
s.settimeout(5)
s.connect(n+'.qmp')
r=s.makefile('rb')
assert 'QMP' in json.loads(r.readline())
def cmd(name,args):
    s.sendall((json.dumps(dict(execute=name,arguments=args))+'\n').encode())
    while True:
        resp=json.loads(r.readline())
        if 'event' in resp:continue
        if 'return' not in resp:raise ValueError(resp)
        return
cmd('qmp_capabilities',{})
cmd('input-send-event',{'events':[dict(type='abs',data=dict(axis=a,value=int(int(v)*32767/z))) for a,v,z in [('x',x,w),('y',y,h)]]})
time.sleep(.25)
for b in buttons:
    for down in (True,False):
        cmd('input-send-event',{'events':[dict(type='btn',data=dict(button=b,down=down))]})
        time.sleep(.12)
time.sleep(.35)
