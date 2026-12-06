#!/usr/bin/env python3
"""Offline backend controls; patched I/O, no NIC/USB/BPF/program access."""
import json,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import afxdp_fanin_live as live
from afxdp_fanin_contract import plan
p=plan('fanin-control-100','enp23s0','enp21s0')
def backend(d):
 b=object.__new__(live.LiveBackend);b.p=p;b.probe=Path('/fake/native');b.directory=Path(d);b.lease=0;b.base=Path('/fake/scripts');b.receiver=None;b.nic_before=None
 b.inspect=lambda:dict(ifindex=5,prog_id=0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0)
 b.nic=lambda:{'rx_errors':0,'rx_missed_errors':0,'tx_errors':0};return b
with tempfile.TemporaryDirectory() as d:
 b=backend(d);calls=[]
 def tool(args,timeout):
  calls.append((args,timeout));Path(args[args.index('--output')+1]).write_text('{}');return ''
 b.tool=tool;b.generate(p)
 cmd,timeout=calls[0]
 assert timeout==3 and cmd[cmd.index('--mode')+1]=='fanin' and cmd[cmd.index('--profile')+1]=='fanin-control-100'
 assert cmd[cmd.index('--count')+1]=='100' and cmd[cmd.index('--pps')+1]=='40000'
 try:b.generate(dict(p,profile='other'))
 except ValueError:pass
 else:raise AssertionError('Open profile admitted')
 called=[]
 class Dummy:
  def __init__(self,cmd,transcript,fd):
   called.append(cmd);self.transcript=transcript;self.transcript.owned=42;self.transcript.deadline=20_000_000_000
   self.process=SimpleNamespace(poll=lambda:None)
   b.inspect=lambda:dict(ifindex=5,prog_id=42,drv_prog_id=42,skb_prog_id=0,hw_prog_id=0)
  def until(self,*args):pass
 with patch.object(live,'OwnedPipeProcess',Dummy):
  ready=b.start_receiver(p,{s:1 for s,_ in p['pairs']})
 assert ready['owned']==42 and called[0][1:8]==['--execute-two','enp21s0','1','20000','100','100','1514']
 assert called[0][8:]==['00:c0:88:01:f6:42','00:c0:88:01:f6:44']
 assert b.attached(42) and not b.attached(43)
 for mutation in ('ifindex','drv_prog_id','prog_id','skb_prog_id','hw_prog_id'):
  row=dict(ifindex=5,prog_id=42,drv_prog_id=42,skb_prog_id=0,hw_prog_id=0);row[mutation]=99;b.inspect=lambda:row
  assert not b.attached(42),mutation
 b.inspect=lambda:dict(ifindex=5,prog_id=99,drv_prog_id=99,skb_prog_id=0,hw_prog_id=0)
 b.receiver=None
 assert not b.empty()
 assert b.cancel_owned() is False # foreign program must not be detached
with patch.object(live.os,'geteuid',return_value=1000):
 b=object.__new__(live.LiveBackend)
 try:b.assert_lease()
 except ValueError:pass
 else:raise AssertionError('Nonroot hardware admission')
# Existing old-source proof is deliberately not a current KD05 proof.
try:live.raw_window({'version':4,'status':'VALID_COUNTER_PACKETS'})
except ValueError:pass
else:raise AssertionError('KD04 admitted as KD05')
print('PASS offline live-backend controls: closed commands, two source identities, live XDP id/mode/interface, foreign no-detach, nonroot and old telemetry rejection')
