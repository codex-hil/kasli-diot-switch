#!/usr/bin/env python3
"""Freeze bounded KD08 first-reject fixture; no device/network access."""
import ast,hashlib,json,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'evidence/kd08-first-reject-v1-2026-10-25';out.mkdir(exist_ok=False);d=out/'deploy';d.mkdir()
old=root/'evidence/kd07-observed-recovery-v1-2026-10-24/deploy'
for name,pin in [('afxdp_rx_probe','8587f347ced96fee1416e42578a4980674c201b9f6df7331b1bb77e7aa8633b6'),('afxdp_rx_two_source','05309789e8703572479ab36a2727a197b6e58adb52cd5e5fe6a26acb5edf3dee')]:
 assert hashlib.sha256((old/name).read_bytes()).hexdigest()==pin;shutil.copy2(old/name,d/name)
shutil.copytree(old/'lib',d/'lib');shutil.copytree(old/'scripts',d/'scripts',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
for f in (root/'scripts').glob('*.py'):shutil.copy2(f,d/'scripts'/f.name)
s=(old/'run.py').read_text().replace('from afxdp_fanin_observed import ObservedLiveBackend as LiveBackend','from kd08_trace_pressure_backend import TracePressureBackend as LiveBackend')
s=s.replace("('fanin-control-20k-100','fanin-overload-100','fanin-control-20k-100')","('fanin-overload-100',)")
s=s.replace("(('control-before','fanin-control-20k-100'),('overload','fanin-overload-100'),('control-after','fanin-control-20k-100'))","(('overload','fanin-overload-100'),)")
s=s.replace("'--version','7'","'--version','8'").replace("'--fpga-version','7'","'--fpga-version','8'").replace('source_proof(proofs[src],src,dst,7)','source_proof(proofs[src],src,dst,8)').replace('uart_version=7','uart_version=8').replace('PASS_FINITE_KD07_CONGESTION_RECOVERY','PASS_FINITE_KD08_FIRST_REJECT_CAPTURE')
s=s.replace(" s['status']='PASS_FINITE_KD08_FIRST_REJECT_CAPTURE'", " history=json.loads((out/'overload/history-assembled.json').read_text());assert history['port']==0 and history['rows'][-1]['event']&4\n s['history_rows']=len(history['rows']);s['history_session']=history['session'];s['first_reject']=history['rows'][-1]\n s['status']='PASS_FINITE_KD08_FIRST_REJECT_CAPTURE'")
assert 'control-20k' not in s and 'ObservedLiveBackend' not in s
ast.parse(s);(d/'run.py').write_text(s)
files={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob('*')) if f.is_file() and '__pycache__' not in f.parts}
(d/'hashes.txt').write_text(''.join(h+'  '+name+'\n' for name,h in files.items()))
(out/'bundle.json').write_text(json.dumps(dict(status='PREPARED_NOT_DEPLOYED',uart_version=8,profile='fanin-overload-100',offered_frames=200,history_capture_seconds=10,history_capture_phase='after generation, before native FINISHED while same receiver attached',native_ack_limits_unchanged=True,fpga_programming=False,files=files),indent=2)+'\n')
print(out)
