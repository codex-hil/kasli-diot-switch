#!/usr/bin/env python3
"""Offline KD04 guards: no sockets, devices, root, leases or hardware traffic."""
import copy,json,tempfile,subprocess,sys
from pathlib import Path
from unittest.mock import patch
from decode_panel_first_fault import decode
from afxdp_trial_checks import fpga_counters
from afxdp_group_snapshot import validate_group_fpga,snapshot_group
from afxdp_stable_snapshot import snapshot
from run_afxdp_duplex import LiveOps
from run_afxdp_cycle import CycleOps,SustainedOps
root=Path(__file__).resolve().parents[1]
raw=bytes(map(int,(root/'evidence/kd04-pipeline-mixed-v1-2026-10-23/results/kd04-bytes.txt').read_text().split()))
a=decode(raw[:235]);b=copy.deepcopy(a);b['sequence']+=1
for bank in b['banks']:bank['generation']+=1
base=dict(status='VALID_COUNTER_PACKETS',version=4,sequence_gaps=0,generations_advance=True,packets=[a,b])
validate_group_fpga(base)
assert all(set(d)==set(a['banks'][0]['counters']) for d in fpga_counters(base,base))
after=copy.deepcopy(base)
for pkt in after['packets']:
 pkt['sequence']+=2
 for bank in pkt['banks']:bank['generation']+=2
 pkt['banks'][1]['counters']['checked_eof']+=1000
assert fpga_counters(base,after)[1]['checked_eof']==1000
reset=copy.deepcopy(after)
for pkt in reset['packets']:
 for bank in pkt['banks']:bank['first_fault_raw']=0;bank['first_fault']=None
assert fpga_counters(base,reset)==fpga_counters(base,after)
for kind in ('version','packet_version','metadata','decoded','schema','cause','drop','stale','link'):
 bad=copy.deepcopy(after)
 for pkt in bad['packets']:
  bank=pkt['banks'][0]
  if kind=='version':bad['version']=3
  elif kind=='packet_version':pkt['version']=3
  elif kind=='metadata':bank['first_fault_raw']|=1<<53
  elif kind=='decoded':bank['first_fault']['pending_words']+=1
  elif kind=='schema':bank['counters']['first_fault_raw']=0
  elif kind=='cause':bank['counters']['fifo_overflow']+=1
  elif kind=='drop':bank['counters']['fifo_overflow']+=1;bank['counters']['reject_data_only']+=1
  elif kind=='link':pkt['link_mask']=6
 if kind=='stale':bad['packets'][1]['banks'][2]['generation']=bad['packets'][0]['banks'][2]['generation']
 try:fpga_counters(base,bad)
 except ValueError:pass
 else:raise AssertionError(kind)
 print('PASS rejected '+kind)
# Version request reaches capture helper; wrong protocol never admitted.
for requested,fixture in [(4,base),(3,base)]:
 calls=[]
 def watch(args,lease,timeout,**kwargs):
  calls.append(args)
  if args[0]=='ethtool':return dict(rc=0,timeout=False,interrupted=False,output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\n')
  assert args[args.index('--version')+1]==str(requested)
  Path(args[args.index('--output')+1]).write_text(json.dumps(fixture))
  return dict(rc=0,timeout=False,interrupted=False,output='')
 with tempfile.TemporaryDirectory() as d:
  for group in (False,True):
   try:
    if group:r=snapshot_group(watch,0,['enp21s0','enp23s0'],d,'group',lambda:{'enp21s0':True,'enp23s0':True},10**12,now=lambda:0,version=requested)
    else:r=snapshot(watch,0,'enp21s0',d,'single',lambda:True,version=requested)
   except ValueError:assert requested==3
   else:assert requested==4
for cls in (LiveOps,CycleOps,SustainedOps):
 with patch(cls.__module__+'.acquire_phase') as acquire:
  obj=cls('/unused','/unused',0,lambda:False,fpga_version=4)
  class Group:
   attached=lambda:None
  obj.snapshot(Group(),None,'baseline')
  assert acquire.call_args.kwargs['version']==4
# CLI choice checked before any execute path; dry run never opens devices.
for name,args in [
 ('run_afxdp_single',['--probe','/unused','--directory','/unused']),
 ('run_afxdp_probe',['--probe','/unused','--interface','enp21s0','--output','/unused']),
 ('run_afxdp_cycle',['--probe','/unused','--probe-sha256','unused','--directory','/unused']),
 ('run_afxdp_duplex',['--probe','/unused','--probe-sha256','unused','--directory','/unused'])]:
 for version in (4,5):
  r=subprocess.run([sys.executable,str(root/'scripts'/str(name+'.py')),*args,'--fpga-version',str(version)],capture_output=True,text=True)
  assert r.returncode==(0 if version==4 else 2),(name,version,r.stderr)
print('PASS KD04 single/group/version propagation, CLI controls and local metadata reset')
