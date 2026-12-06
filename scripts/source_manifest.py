#!/usr/bin/env python3
"""Record the exact subsystem HDL used by a build, including uncommitted edits."""
import hashlib,json,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1]
label=sys.argv[1];out=Path(sys.argv[2])
paths=[*sorted((r/'rtl').glob('*.vhd')),*sorted((r/'gateware').glob('*.py')),
 *sorted((r/'adapters/satcat5').glob('*.vhd')),*sorted((r/'scripts').glob('*.tcl')),
 r/'build'/('full-'+label)/'switch_top.v',r/'sources.lock.json',r/'requirements-gateware.lock.txt']
paths+=sorted((r/'build'/('full-'+label)).glob('*.init'))
files={str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
blob=json.dumps(files,sort_keys=True).encode()
digest=hashlib.sha256(blob).hexdigest()
if out.exists() and json.loads(out.read_text()).get('source_digest')!=digest:
 raise SystemExit('Build label already contains another source version; choose a fresh label.')
snapshot=out.parent/'source_snapshot'
for p in paths:
 dst=snapshot/p.relative_to(r);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(p.read_bytes())
head=(r/'.git/HEAD').read_text().strip()
if head.startswith('ref: '): head=(r/'.git'/head[5:]).read_text().strip()
n=int(label.split('-')[0])
record={'project_version':'prototype-v0.1-development','toolchain':'Vivado2025.2',
 'max_threads':int(sys.argv[3]) if len(sys.argv)>3 else 4,'flood_only':'flood' in label,
 'physical_ports':n,'cpu_ports':1,'core_data_bytes':4 if n<4 else (8 if n<8 else 16),
 'git_head':head,
 'source_digest':digest,'generated_input':label,
 'part':'xc7a200tffg1156-3','files':files}
out.write_text(json.dumps(record,indent=2)+'\n')
