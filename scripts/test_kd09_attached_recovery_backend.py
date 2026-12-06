#!/usr/bin/env python3
"""Mocked calibration/pressure/pre-ACK integration; no socket/UART/hardware access."""
import json,tempfile,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from afxdp_fanin_live import raw_window
from afxdp_fanin_contract import plan
from kd09_attached_recovery_backend import AttachedRecoveryBackend
from kd09_attached_probe import frame,SOURCES
from test_kd09_recovery_interval import fixture,history,before as pressure_final,root
p=root/'evidence/kd09-pressure-hardware-v1-2026-10-26/results/overload'
pressure_before=raw_window(json.loads(sorted(p.glob('baseline-attempt-*-kd9.json'))[-1].read_text()),9)[-1]
for mode in ('success','uncalibrated','owner','late_admission','late_capture','bad_probe','counter_reset','history_mismatch'):
 with tempfile.TemporaryDirectory() as t:
  b=AttachedRecoveryBackend.__new__(AttachedRecoveryBackend);b.directory=Path(t);b.base=root/'scripts';b.lease=0;b.uart_version=9;b.p=plan('fanin-overload-100','enp23s0','enp21s0')
  clock=[1_000_000_000];b.now=lambda:clock[0];b.receiver=SimpleNamespace(transcript=SimpleNamespace(owned=17,deadline=20_000_000_000));b.attached=lambda n:n==17 and mode!='owner'
  b.arm_history=lambda plan:setattr(b,'history_capture',SimpleNamespace(ready={'end_ns':11_000_000_000}))
  b.recovery_baseline_observed_ns=clock[0]
  b.rx_spacing_before=pressure_before;b.recovery_pressure_final_raw=pressure_final
  (b.directory/b.history_filename).write_bytes((p/'history-attached-kd09.json').read_bytes())
  h=copy.deepcopy(history)
  if mode=='history_mismatch':h['rows'][0]['free']+=1
  b.save('history-assembled.json',h)
  def probe(lease,owned,attached,phase):
   cases=[]
   for i,src in enumerate(SOURCES):
    data=frame(src,bytes(16),i).hex();cases.append(dict(source=src,destination='enp21s0',size_without_fcs=60,sent_hex=data,received_hex=[] if mode=='bad_probe' and phase=='recovery' else [data]))
   return dict(status='PASS_TWO_ATTACHED_L2_PROBES',phase=phase,owned=owned,started_ns=clock[0],ended_ns=clock[0]+100_000_000,cases=cases)
  def tool(args,timeout):
   assert timeout==4 and args[args.index('--duration')+1]=='3' and args[args.index('--version')+1]=='9'
   Path(args[args.index('--output')+1]).write_text(json.dumps(fixture('firstfault' if mode=='counter_reset' else None)));clock[0]=30_000_000_000 if mode=='late_capture' else 27_000_000_000
  b.tool=tool
  with patch('kd09_attached_recovery_backend.probe',side_effect=probe):
   try:
    if mode!='uncalibrated':b.after_baseline(owned=17,native_deadline_ns=20_000_000_000,baseline_raw=pressure_before)
    clock[0]=24_000_000_000 if mode=='late_admission' else 23_000_000_000
    b.before_ack(owned=17,native_deadline_ns=20_000_000_000,pressure_before_raw=pressure_before,pressure_after_raw=pressure_final)
   except ValueError:assert mode!='success',mode
   else:
    assert mode=='success' and json.loads((b.directory/'attached-recovery.json').read_text())['status']=='PASS_TWO_FRAME_ATTACHED_RECOVERY_BEFORE_ACK'
   if mode!='success':assert not (b.directory/'attached-recovery.json').exists()
print('PASS mocked attached recovery backend,calibration/pre-ACK budget/frozen-state checks and7negative paths; NOT hardware qualification')
