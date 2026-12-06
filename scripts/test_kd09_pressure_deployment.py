#!/usr/bin/env python3
"""Offline bundle integrity, explicit source CLI and raw proof checks."""
import ast,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from prepare_kd09_pressure import prepare,NATIVE,ROOT
from kd09_test_model import capture
from afxdp_trial_checks import fpga_counters
before,after=capture(0,1,10),capture(2,3,1010)
assert fpga_counters(before,after)[2]['checked_eof']==1000
for fault in ('raw','stale','transport','native'):
 b=copy.deepcopy(after)
 if fault=='raw':b['raw_hex']=b['raw_hex'][:-2]+'ff'
 if fault=='stale':b=capture(2,1,1010)
 if fault=='transport':b['rx_spacing_transport_valid']=False
 if fault=='native':b['native_counter_window_valid']=False
 try:fpga_counters(before,b)
 except ValueError:pass
 else:raise AssertionError('Invalid source evidence accepted: '+fault)
for name,args in [('run_afxdp_single.py',['--probe','/nonexistent','--directory','/nonexistent']),('run_afxdp_probe.py',['--probe','/nonexistent','--interface','enp21s0','--output','/nonexistent'])]:
 for v in (8,9):
  r=subprocess.run([sys.executable,str(ROOT/'scripts'/name),'--fpga-version',str(v),*args],capture_output=True,text=True,timeout=5)
  assert r.returncode==0 and 'Dry run' in r.stdout,(name,v,r.stderr)
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'bundle';m=prepare(out);d=out/'deploy'
 assert m['uart_version']==9 and not m['fpga_programming'] and m['repetitions']==1 and m['profile']=='fanin-overload-100' and m['complete_first_reject_history_required'] and m['bounded_overflow_conservation_required']
 assert m['native_deadline_seconds']==20 and m['capture_reserve_ns']==300000000
 for n,h in m['files'].items():assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
 for n,h in NATIVE.items():assert m['files'][n]==h
 s=(d/'run.py').read_text();ast.parse(s)
 assert "'--version','8'" not in s and "'--fpga-version','8'" not in s and 'uart_version=8' not in s
 assert "fanin-control-20k-100" not in s
 for guard in ("fcntl.flock(0,fcntl.LOCK_EX|fcntl.LOCK_NB)","CODEX-HIL-STATION1","CLEANUP_UNKNOWN_RETAIN_LEASES","source_proof(proofs[src],src,dst,9)","rx-spacing-observation.json"):assert guard in s
 assert not list(d.glob('*.bit'))
 try:prepare(out)
 except FileExistsError:pass
 else:raise AssertionError('Existing bundle overwritten')
print('PASS KD09 pressure source native+raw gates,4bad-proof cases,legacy/9 dry-run CLIs, frozen bundle integrity/lease/deadline/cleanup structure; no hardware')
