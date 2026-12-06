#!/usr/bin/env python3
"""Freeze one existing20k control with conditional history; no hardware access."""
import argparse,ast,hashlib,json,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1];old=root/'evidence/kd08-first-reject-v1-2026-10-25/deploy'
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--parallel',action='store_true');parser.add_argument('--output');args=parser.parse_args()
out=root/(args.output or ('evidence/kd08-control-trace-v2-2026-10-25' if args.parallel else 'evidence/kd08-control-trace-v1-2026-10-25'));out.mkdir(exist_ok=False);d=out/'deploy';d.mkdir()
for name,pin in [('afxdp_rx_probe','8587f347ced96fee1416e42578a4980674c201b9f6df7331b1bb77e7aa8633b6'),('afxdp_rx_two_source','05309789e8703572479ab36a2727a197b6e58adb52cd5e5fe6a26acb5edf3dee')]:
 assert hashlib.sha256((old/name).read_bytes()).hexdigest()==pin;shutil.copy2(old/name,d/name)
shutil.copytree(old/'lib',d/'lib');shutil.copytree(old/'scripts',d/'scripts',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
for f in (root/'scripts').glob('*.py'):shutil.copy2(f,d/'scripts'/f.name)
s=(old/'run.py').read_text().replace('TracePressureBackend as LiveBackend','TraceControlBackend as LiveBackend').replace('fanin-overload-100','fanin-control-20k-100').replace("('overload',","('control',")
s=s.replace(" history=json.loads((out/'overload/history-assembled.json').read_text());assert history['port']==0 and history['rows'][-1]['event']&4\n s['history_rows']=len(history['rows']);s['history_session']=history['session'];s['first_reject']=history['rows'][-1]\n s['status']='PASS_FINITE_KD08_FIRST_REJECT_CAPTURE'", " observation=json.loads((out/'control/history-observation.json').read_text());assert observation['status']=='NO_FROZEN_HISTORY_DURING_CAPTURE','Control history conflicts with lossless counters'\n s['history_observation']=observation\n s['status']='PASS_FINITE_KD08_LOSSLESS_CONTROL'")
if args.parallel:s=s.replace('from kd08_trace_pressure_backend import TraceControlBackend as LiveBackend','from kd08_parallel_trace_backend import ParallelTraceControlBackend as LiveBackend')
assert "PASS_FINITE_KD08_LOSSLESS_CONTROL" in s and ('TraceControlBackend' in s) and 'fanin-overload-100' not in s
ast.parse(s);(d/'run.py').write_text(s)
files={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob('*')) if f.is_file() and '__pycache__' not in f.parts}
(d/'hashes.txt').write_text(''.join(h+'  '+n+'\n' for n,h in files.items()))
(out/'bundle.json').write_text(json.dumps(dict(status='PREPARED_NOT_DEPLOYED',parallel_history=args.parallel,uart_version=8,profile='fanin-control-20k-100',offered_frames=200,repetitions=1,history_capture_seconds=10,lossless_grade_required=True,background_limit=16,fpga_programming=False,files=files),indent=2)+'\n');print(out)
