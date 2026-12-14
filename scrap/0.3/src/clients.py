"""Report the crates and Go modules recorded in the signed CLIs, without using host profiles."""
import os,subprocess as sp, json, zlib, tempfile, re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
os.chdir(root/'build')
out=root/'release/audit'
with tempfile.TemporaryDirectory(dir='test') as tmp:
    repo=Path('payload/repo/x86_64')
    sp.run(['bin/apk','--keys-dir',Path('payload/keys').absolute(),'extract','--no-chown','--destination',tmp,repo/'codex-cli-0.177.3-r3.apk',repo/'mihomo-1.19.35-r3.apk'],check=True,stdout=sp.DEVNULL)
    folder=Path(tmp).absolute()/'usr/bin'
    cmd=folder/'codex'
    section=next(line for line in sp.check_output(['readelf','-WS',cmd],text=True).splitlines() if ' .dep-v0 ' in line).split()
    with cmd.open('rb') as stream:
        stream.seek(int(section[4],16))
        info=json.loads(zlib.decompress(stream.read(int(section[5],16))))
    crates=info['packages']
    assert any(p['name']=='codex-cli' and p['version']=='0.177.3' for p in crates)
    assert not any(p['name'] in ('v8','deno_core') for p in crates)
    (out/'codex-crates.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
    print('Codex CLI',len(crates),'Cargo entries in .dep-v0, including build dependencies.')
    go=Path('agents/bldroot/usr/bin/go')
    if go.exists():
        output=sp.check_output(['bwrap','--unshare-all','--ro-bind',Path('agents/bldroot').absolute(),'/','--dev','/dev','--proc','/proc','--tmpfs','/tmp','--ro-bind',folder/'mihomo','/tmp/mihomo','--clearenv','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin','--chdir','/tmp','/usr/bin/go','version','-m','/tmp/mihomo'],text=True)
        rows=[r for r in output.splitlines() if r.startswith(('\tdep\t','\tmod\t','\t=>\t','\tpath\t'))]
        assert len(rows)>50
        (out/'mihomo-modules.tsv').write_text('kind\tpath\tversion\tchecksum\n'+''.join(x[1:]+'\n' for x in rows))
        print('Mihomo',sum(s.startswith('\tdep\t') for s in rows),'recorded Go dependencies.')
    else:
        raise RuntimeError('Use the Go compiler from the archived signed build packages.')
