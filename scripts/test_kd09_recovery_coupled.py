#!/usr/bin/env python3
"""Coupled real executor/backend with mocked native/observer/tool I/O; no hardware."""
import copy,json,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from functools import reduce
from operator import xor
from decode_panel_rx_spacing import StreamDecoder
from afxdp_fanin_executor import execute,CleanupUnknown
from afxdp_fanin_contract import plan
from afxdp_fanin_live import raw_window
from kd09_attached_recovery_backend import AttachedRecoveryBackend
from kd09_attached_probe import frame,SOURCES
from test_kd09_recovery_interval import fixture,root
p=root/'evidence/kd09-pressure-hardware-v1-2026-10-26';o=p/'results/overload'
baseline=json.loads(sorted(o.glob('baseline-attempt-*-kd9.json'))[-1].read_text())
final=json.loads((o/'final-attempt-0-kd9.json').read_text());history_cap=json.loads((o/'history-attached-kd09.json').read_text());streams=json.loads((p/'audit.json').read_text())['streams']
def calibrated(capture):
 # Synthetic known calibration frames included in pressure RX accounting.
 c=copy.deepcopy(capture);wire=bytearray()
 for packet in raw_window(capture,9):
  part=bytearray(packet)
  for port in (1,2):
   for pos in (34+72*port,1058+104*port+8,1058+104*port+8+8*8):
    part[pos:pos+8]=(int.from_bytes(part[pos:pos+8],'little')+1).to_bytes(8,'little')
  part[-1]=reduce(xor,part[:-1],0);wire+=part
 c['raw_hex']=wire.hex();c['packets']=StreamDecoder().feed(wire);return c
final=calibrated(final);history_cap=calibrated(history_cap)
class Backend(AttachedRecoveryBackend):
 def __init__(self,directory,mode):
  self.directory=Path(directory);self.base=root/'scripts';self.lease=0;self.uart_version=9;self.p=plan('fanin-overload-100','enp23s0','enp21s0');self.receiver=None;self.mode=mode;self.clock=0;self.alive=False;self.acked=False;self.cancelled=False;self.events=[];self.nic_before=self.nic_after=None
 def now(self):return self.clock
 def assert_lease(self):self.events.append('lease');return True
 def assert_static(self):self.events.append('static')
 def queue_proofs(self,p):return {s:1 for s in SOURCES}
 def start_receiver(self,p,queues):
  self.alive=True;self.clock=1_000_000_000
  self.receiver=SimpleNamespace(transcript=SimpleNamespace(owned=17,deadline=20_000_000_000),until=self.until)
  return dict(owned=17,deadline=20_000_000_000)
 def until(self,state,timeout):assert state=='FINISHED';self.events.append('finished');self.clock=20_000_000_000
 def attached(self,owned):return self.alive and owned==17
 def nic(self):return {'rx_errors':0,'rx_missed_errors':0,'tx_errors':0}
 def tool(self,args,timeout):
  target=Path(args[args.index('--output')+1])
  if 'panel_pktgen_calibrate.py' in args[1]:
   self.events.append('generate');self.clock+=1_000_000_000;value=json.loads((o/'generator.json').read_text())
  elif target.name.startswith('preflight-'):value=baseline
  elif target.name.startswith('baseline-'):self.events.append('baseline');self.clock=9_000_000_000;value=baseline
  elif target.name.startswith('final-'):
   self.events.append('final');self.clock=23_000_000_000;value=final
   if self.mode=='owner_loss':self.alive=False
   if self.mode=='history_mutation':
    h=json.loads((self.directory/'history-assembled.json').read_text());h['rows'][0]['free']+=1;self.save('history-assembled.json',h)
  elif target.name=='recovery-final-kd9.json':
   assert timeout==4;self.events.append('recovery-capture');self.clock=30_000_000_000 if self.mode=='late_capture' else 26_500_000_000;value=calibrated(fixture('firstfault' if self.mode=='counter_reset' else None))
  else:raise AssertionError(args)
  target.write_text(json.dumps(value));return ''
 def write_private_ack(self,owned,token):
  assert owned==17 and token==b'A' and self.clock<29_000_000_000
  assert json.loads((self.directory/'attached-recovery.json').read_text())['status']=='PASS_TWO_FRAME_ATTACHED_RECOVERY_BEFORE_ACK'
  self.events.append('ack');self.acked=True
 def receive_results(self):
  result=copy.deepcopy(streams)
  if self.mode=='bad_native':
   for x in result.values():x.update(unique=100,missing=0)
  return result
 def cleanup_owned(self):
  self.events.append('cleanup');observer=self.cancel_observer();self.alive=False
  return observer and self.mode!='unknown_cleanup'
 def cancel_owned(self):
  self.events.append('cancel');self.cancelled=True;self.alive=False
  return self.cancel_observer() and self.mode!='unknown_cleanup'
for mode in ('success','calibration_failure','slow_calibration','missing_history','history_mutation','owner_loss','late_capture','counter_reset','bad_native','unknown_cleanup','observer_unknown'):
 with tempfile.TemporaryDirectory() as t:
  b=Backend(t,mode)
  class Capture:
   def __init__(self,*args,**kwargs):
    b.events.append('arm');self.ready=dict(started_ns=b.clock,end_ns=b.clock+10_000_000_000);self.cancelled=False
   def wait(self):
    b.clock=19_000_000_000
    (b.directory/b.history_filename).write_text(json.dumps(baseline if mode=='missing_history' else history_cap))
   def cancel(self):self.cancelled=True;return mode!='observer_unknown'
  def probe(lease,owned,attached,phase):
   assert attached(owned);b.events.append(phase)
   if phase=='calibration':
    assert b.events.index('baseline')<b.events.index('arm')<b.events.index(phase)
    if mode=='calibration_failure':raise ValueError('Kernel delivery absent')
   start=b.clock;b.clock+=800_000_000 if mode=='slow_calibration' else 200_000_000
   return dict(status='PASS_TWO_ATTACHED_L2_PROBES',phase=phase,owned=owned,started_ns=start,ended_ns=b.clock,cases=[dict(source=s,destination='enp21s0',size_without_fcs=60,sent_hex=frame(s,bytes(16),i).hex(),received_hex=[frame(s,bytes(16),i).hex()]) for i,s in enumerate(SOURCES)])
  with patch('kd08_parallel_trace_backend.OwnedHistoryCapture',Capture),patch('kd09_attached_recovery_backend.probe',side_effect=probe):
   try:r=execute(b.p,b,{'enp23s0':2,'enp25s0':1})
   except (ValueError,CleanupUnknown) as e:
    assert mode!='success',e
    assert isinstance(e,CleanupUnknown)==(mode in ('unknown_cleanup','observer_unknown')),(mode,e)
    assert b.acked==(mode in ('bad_native','unknown_cleanup','observer_unknown')),(mode,b.events)
    if mode in ('calibration_failure','slow_calibration'):assert 'generate' not in b.events
   else:
    assert mode=='success' and r['unique']==107 and r['missing']==r['tx_overflow']==93 and r['unattributed_ingress']==4
    assert b.events.index('recovery-capture')<b.events.index('ack')<b.events.index('cleanup')
   assert not b.alive and b.history_capture.cancelled
print('PASS coupled executor/observer/calibration/pressure/pre-ACK recovery and10negative paths; mocked I/O only')
