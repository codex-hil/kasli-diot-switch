#!/usr/bin/env python3
"""Synthetic recovery bytes derived from immutable pressure anchor, not HW evidence."""
import json,copy
from pathlib import Path
from functools import reduce
from operator import xor
from afxdp_fanin_live import raw_window
from decode_panel_rx_spacing import StreamDecoder
from kd09_recovery_interval import validate
root=Path(__file__).resolve().parents[1];p=root/'evidence/kd09-pressure-hardware-v1-2026-10-26'
cap=json.loads((p/'results/overload/final-attempt-0-kd9.json').read_text());before=raw_window(cap,9)[-1];history=json.loads((p/'audit.json').read_text())['history']
def fixture(fault=None):
 wire=b''
 for k in (1,2):
  b=bytearray(before);b[3]=(b[3]+k)%256
  def add(at,width,n):b[at:at+width]=(int.from_bytes(b[at:at+width],'little')+n).to_bytes(width,'little')
  for at in range(6,34,4):add(at,4,k)
  for port in (1,2):
   if not(fault=='missing_rx' and port==2):add(34+72*port,8,1)
  for port in range(3):
   add(410+64*port,8,1000*k)
   if port==0:add(418,8,120)
   add(1058+104*port+4,4,k)
   if port in (1,2):
    add(1058+104*port+8,8,1);add(1058+104*port+8+8*8,8,1)
  if fault=='overflow':add(250,8,1);add(282,8,1)
  if fault=='firstfault':b[378:386]=bytes(8)
  if fault=='link':add(450,8,1)
  if fault=='reset':add(458,8,1)
  if fault=='inactive':add(466,8,1)
  if fault=='history_content':add(610+8,2,1)
  if fault=='history_invalid':b[603]=5
  if fault=='stale_generation':b[6:10]=before[6:10]
  b[-1]=reduce(xor,b[:-1],0);wire+=bytes(b)
 d=StreamDecoder();rows=d.feed(wire)
 return dict(version=9,status='VALID_COUNTER_PACKETS',raw_hex=wire.hex(),packets=rows,native_counter_window_valid=True,rx_spacing_transport_valid=True,scope='SYNTHETIC RECOVERY MODEL ONLY')
r=validate(before,fixture(),history);assert r['status']=='PASS_ATTACHED_RECOVERY_COUNTER_INTERVAL' and r['rx_delta']==[0,1,1]
for fault in ('overflow','firstfault','link','reset','inactive','history_content','history_invalid','stale_generation','missing_rx'):
 try:validate(before,fixture(fault),history)
 except ValueError:pass
 else:raise AssertionError('Recovery fault accepted: '+fault)
h=copy.deepcopy(history);h['rows']=h['rows'][:-1]
try:validate(before,fixture(),h)
except ValueError:pass
else:raise AssertionError('Incomplete anchor accepted')
print('PASS synthetic recovery interval and10negative state/epoch/reset/drop/conservation gates; no hardware')
