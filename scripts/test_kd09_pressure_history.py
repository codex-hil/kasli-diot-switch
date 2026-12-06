#!/usr/bin/env python3
"""Required pressure history, explicit protocol/profile and immutable raw inputs."""
import copy,tempfile
from pathlib import Path
from kd09_parallel_trace_backend import RxSpacingPressureBackend
from kd09_test_model import capture
from afxdp_fanin_live import raw_window
root=Path(__file__).resolve().parents[1]
raw=bytes(map(int,(root/'evidence/kd09-mixed-v1-2026-10-25/uart_bytes.txt').read_text().split()))
parts=[raw[602:1058],raw[1371+602:1371+1058]]
for mode in ('complete','absent','incomplete','terminal','wrong_port','wrong_profile','wrong_version','missing_baseline','cached_tamper'):
 with tempfile.TemporaryDirectory() as d:
  pieces=list(parts)
  if mode=='incomplete':pieces[1]=pieces[0]
  if mode=='terminal':
   last=bytearray(pieces[1]);last[8+2*56+20]&=~4;pieces[1]=bytes(last)
  if mode=='wrong_port':pieces=[bytes([1])+p[1:] for p in pieces]
  c=capture(2,3,110,trace_parts=None if mode=='absent' else pieces)
  if mode=='cached_tamper':c['packets'][0]['trace']['rows'][0]['session']+=1
  b=RxSpacingPressureBackend.__new__(RxSpacingPressureBackend);b.uart_version=8 if mode=='wrong_version' else 9
  b.p={'profile':'fanin-control-20k-100' if mode=='wrong_profile' else 'fanin-overload-100'};b.directory=Path(d);saved={};b.save=lambda n,x:saved.__setitem__(n,x)
  if mode!='missing_baseline':b.rx_spacing_before=raw_window(capture(0,1,10),9)[-1]
  try:b.record_history_capture(c)
  except ValueError:assert mode!='complete',mode
  else:
   assert mode=='complete',mode
   assert saved['history-observation.json']['status']=='COMPLETE_FROZEN_HISTORY_CAPTURED'
   h=saved['history-assembled.json'];assert len(h['rows'])==11 and h['rows'][-1]['event']&4
   assert saved['rx-spacing-observation.json']['status']=='RX_MEASUREMENT_NOT_QUALIFIED'
print('PASS KD09 pressure complete11row history and8rejections; real VHDL trace chunks with synthetic native/RX counters; no hardware')
