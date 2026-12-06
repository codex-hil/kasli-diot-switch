#!/usr/bin/env python3
"""Freeze an EKF diagnostic smoke bundle; no device/network access."""
import argparse,ast,hashlib,json,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default='evidence/panel3-kd08-smoke-v2-2026-10-25');args=parser.parse_args()
out=root/args.output;out.mkdir(exist_ok=False)
d=out/'deploy';d.mkdir()
old=root/'evidence/panel3-kd07-smoke-v1-2026-10-24/deploy'
for name in ('ekf_panel_jtag.cfg','panel_frame_test.py'):
 shutil.copy2(old/name,d/name)
for name in ('capture_panel_counters.py','wait_panel_ready.py','panel_counter_window.py','decode_first_fault.py','decode_panel_counters.py','decode_panel_first_fault.py','decode_panel_reject_counters.py','decode_panel_rx_tx.py','decode_panel_tx_reject.py','decode_panel_progress.py','decode_panel_trace.py','decode_fifo_trace.py'):
 shutil.copy2(root/'scripts'/name,d/name)
s=(old/'remote_main.py').read_text()
s=s.replace("ready('before-ready',6)","ready('before-ready',7)").replace('Previous qualified KD06','Previous qualified KD07')
s=s.replace("ready('candidate-ready',7)","ready('candidate-ready',8)").replace("ready('final-ready',7)","ready('final-ready',8)").replace("ready('restore-ready',6)","ready('restore-ready',7)")
s=s.replace("packet['version']==7","packet['version']==8").replace('KD07 finite24','KD08 finite24').replace('KD07_4K_TX_PROGRESS_DIAGNOSTIC','KD08_4K_TRACE_P0_DIAGNOSTIC')
s=s.replace("  s['progress_deltas'].append(delta)","  assert all(delta[k]==0 for k in ('link_down_edges','reset_rise_edges','inactive_cycles')),'Link/restart/inactive during smoke'\n  s['progress_deltas'].append(delta)")
s=s.replace("shutdown'],30)==0","shutdown'],max(90,int((r/bit).stat().st_size*16/1000000)+20))==0")
ast.parse(s);(d/'remote_main.py').write_text(s)
for name,source,expected in [('candidate.bit',root/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25/bitstream-kd08-v2/panel3-switch-trace-p0-ib4.bit','6dab60b96b596ded105d53d27d06d7b0429e69ef93354c4c78b5751bfb1d273e'),('golden.bit',root/'evidence/panel3-switch-progress-ib4-v1-2026-10-24/bitstream-kd07-v1/panel3-switch-progress-ib4.bit','dc7258d81740495b85fd806385ac3e75ff616e17ab6d6c56eb05d74b7c9af32a')]:
 assert hashlib.sha256(source.read_bytes()).hexdigest()==expected;shutil.copy2(source,d/name)
files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.iterdir()) if f.is_file()}
(d/'hashes.txt').write_text(''.join(h+'  '+name+'\n' for name,h in files.items()))
(out/'bundle.json').write_text(json.dumps(dict(status='PREPARED_NOT_DEPLOYED',files=files,candidate_version=8,baseline_and_rollback_version=7,scope='24finiteforwardingcases; notload/tracefreeze qualification',requires='sortedlocalEKF+DIOTleases and remoteFD9 throughoutprogram/UART/network/rollback'),indent=2)+'\n')
print(out)
