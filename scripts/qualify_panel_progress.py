#!/usr/bin/env python3
"""Exact KD07 offline gate before bitgen, never hardware signoff."""
import hashlib,json,subprocess,sys
from pathlib import Path
from check_panel_progress_graph import check as graph
from check_panel_progress_enables import check as enables
from review_panel_progress_endpoints import check as endpoints
from check_panel_progress_history import check as history
p=Path(sys.argv[1]);route=p/'reports/route.dcp'
assert hashlib.sha256(route.read_bytes()).hexdigest()=='397b709cfd944d83d1361dcbb74316ee80a83f51792c3b77ed26739de79b4662'
for line in (p/'reports/remote-artifacts.sha256').read_text().splitlines():
 h,n=line.split()
 if n=='synth.dcp':continue
 assert hashlib.sha256((p/'reports'/n).read_bytes()).hexdigest()==h,n
subprocess.run([sys.executable,str(Path(__file__).with_name('check_panel_progress_physical.py')),str(p/'reports')],check=True,capture_output=True)
r=dict(status='PASS_EXACT_KD07_OFFLINE_GATES_NOT_HARDWARE_SIGNOFF',route_sha256=hashlib.sha256(route.read_bytes()).hexdigest(),graph=graph(p),enables=enables(p),endpoints=endpoints(p),history=history(p),raw_findings_retained=True,scope='Combines report bounds, exact endpoint/bit/enable/reset checks and existing simulations; no analog MTBF or hardware result; bitgen must independently enforce final DRC')
(p/'qualification.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
