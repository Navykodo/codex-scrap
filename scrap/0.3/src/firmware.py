"""Only firmware for the 5511 RTX3060 platform, from verified Chimera splits."""
from pathlib import Path
import shutil, hashlib, os
os.chdir(Path(__file__).resolve().parents[1]/'build')
root=Path("fw/usr/lib/firmware").resolve()
pkg=Path("desktop/main/firmware-g15")
files=pkg/'files'
if files.exists():shutil.rmtree(files)
files.mkdir(parents=True)
records=[]
def take(reason,*names):
 for name in names:
  items=sorted(root.glob(name))
  if not items:raise ValueError(name)
  for p in items:
   path=p.relative_to(root)
   assert p.resolve().is_relative_to(root)
   dest=files/'firmware'/path
   dest.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(p,dest)
   records.append(f'{hashlib.sha256(dest.read_bytes()).hexdigest()}  {path}  {reason}')
take("Tiger Lake-H CPUID 806d1","intel-ucode/06-8d-01")
take("Tiger Lake graphics if hybrid mode is enabled","i915/tgl_dmc_ver2_12.bin.zst","i915/tgl_guc_70.bin.zst","i915/tgl_huc.bin.zst")
take("Intel AX201 8086:43f0, RF HR B5", "iwlwifi-QuZ-a0-hr-b0-77.ucode.zst")
take("Bluetooth 8087:0026, Intel 19-0-4", "intel/ibt-19-0-4.sfi.zst", "intel/ibt-19-0-4.ddc.zst")
take("Killer E2600 XID 541, RTL8168h MAC VER 46", "rtl_nic/rtl8168h-2.fw.zst")
take("Tiger Lake-H SOF, Realtek ALC3254, two DMICs", "intel/sof/sof-tgl-h.ri", "intel/sof-tplg/sof-hda-generic-2ch.tplg")
# Keep the fallback paths for the sole active graphics adapter and hybrid display mode.
for sub in ('acr','gr','nvdec','sec2','gsp'):
 take("GA106M Nouveau",f'nvidia/ga106/{sub}/'+('*570.144.bin.zst' if sub=='gsp' else '*.zst'))
(files/'firmware.tsv').write_text('\n'.join(sorted(records))+'\n')
print(len(records),'firmware files')
shutil.copytree('fw/usr/share/licenses',files/'licenses')
shutil.copyfile('cports/main/ucode-intel/files/ucode_intel',files/'ucode_intel')
(files/'ucode-intel').write_text('IUCODE_TOOL_SCANCPUS=no\n')
shutil.copyfile('../src/firmware-template.py',pkg/'template.py')
