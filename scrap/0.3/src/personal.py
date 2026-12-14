"""Copy the selected workstation files as plain data, outside cports and the source archive."""
from pathlib import Path
import os, subprocess, tempfile, tomllib, yaml, json, re, sys
root = Path(__file__).resolve().parents[1]
os.chdir(root)
os.umask(0o077)
def collect():
    home=Path.home()
    cfg=(home/'.codex/config.toml').read_bytes()
    t=tomllib.loads(cfg.decode())
    cp=Path(t['model_catalog_json'])
    assert cp.is_relative_to(home/'.codex') and cp.is_file() and not cp.is_symlink()
    models=cp.read_bytes()
    json.loads(models)
    provider=t['model_providers'][t['model_provider']]
    assert provider['base_url'].startswith('https://') and re.fullmatch('[A-Z_][A-Z0-9_]*',provider['env_key'])
    # No authentication database and no environment variable value are read.
    proxy=home/'.local/share/io.github.clash-verge-rev.clash-verge-rev'
    original=(proxy/'clash-verge.yaml').read_bytes()
    c=yaml.safe_load(original)
    assert c['mode']=='rule' and not c['allow-lan'] and c['mixed-port']==7897 and c['tun']['enable']
    assert len(c['proxies'])==3 and len(c['proxy-groups'])==2 and len(c['rules'])==144
    assert not any(c.get(k) for k in ('listeners','rule-providers','proxy-providers','external-controller','external-ui','external-controller-tls','post-up','post-down','script'))
    # The GUI socket is specific to Clash Verge. Do not expose a controller.
    for k in ('external-controller-unix','external-controller','secret','external-controller-cors'): c.pop(k,None)
    c['bind-address']='127.0.0.1'
    routes=c['tun'].setdefault('route-exclude-address',[])
    if '192.0.2.0/24' not in routes:routes.append('192.0.2.0/24')
    result={'config.toml':cfg,'models.json':models,'provider-env':(provider['env_key']+'\n').encode(),
        'config.yaml':yaml.safe_dump(c,allow_unicode=True,sort_keys=False).encode(),
        'Country.mmdb':(proxy/'Country.mmdb').read_bytes(),'geosite.dat':(proxy/'geosite.dat').read_bytes()}
    assert not any(b'PRIVATE KEY-----' in v for v in [cfg,models])
    return result
def main():
    files=collect()
    with tempfile.TemporaryDirectory(dir='/dev/shm',prefix='g15-') as temp:
        d=Path(temp)
        for k in ('config.yaml','Country.mmdb','geosite.dat'): (d/k).write_bytes(files[k])
        p=subprocess.run(['bwrap','--unshare-all','--die-with-parent','--ro-bind',root/'build/bootstrap/usr/lib','/lib','--dev','/dev','--proc','/proc','--bind',d,'/data',
            '--ro-bind',root/'build/proxy-check/usr/bin/mihomo','/mihomo','--chdir','/data','/mihomo','-d','/data','-t'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)
        assert p.returncode==0, 'offline validation'
    output=root/'build/ram/payload/personal'
    if '--verify' not in sys.argv:
        output.mkdir(mode=0o700)
        for k,value in files.items():
            with (output/k).open('xb') as f:f.write(value)
    assert output.stat().st_mode & 0o077 == 0
    assert sorted(p.name for p in output.iterdir())==sorted(files)
    for k,v in files.items():
        f=output/k
        assert f.is_file() and not f.is_symlink() and f.read_bytes()==v and f.stat().st_mode & 0o077 == 0
    print('Current Codex settings and model catalog verified. Mihomo rules and offline validation passed.')
if __name__=='__main__':
    try: main()
    except Exception as e:
        import traceback
        print('Personal build failed:',type(e).__name__,'at',[(f.name,f.lineno) for f in traceback.extract_tb(e.__traceback__) if f.filename.endswith('personal.py')])
        sys.exit(1)
