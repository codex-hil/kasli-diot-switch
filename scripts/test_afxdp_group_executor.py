#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
from afxdp_group_executor import execute_group,generator_group_check
from afxdp_group_snapshot import acquire_phase
PAIRS=(('enp23s0','enp21s0'),('enp21s0','enp23s0'))
class Proc:
 def __init__(self):self.rc=None
 def poll(self):return self.rc
class Lifecycle(unittest.TestCase):
 def case(self,fault=None,pairs=PAIRS,profile='sanity',kd07=False):
  from afxdp_sustained_plan import PROFILE,sustained_values
  values=sustained_values() if profile==PROFILE else dict(count=1000,size=60,pps=1000)
  count,size,pps=(values[k] for k in ('count','size','pps'));duration_ns=(35 if profile==PROFILE else 15)*1_000_000_000
  clock=[0];events=[];fixture=json.loads((Path(__file__).resolve().parents[1]/'evidence/afxdp-probe-hardware-2026-10-21/before-ready-window0.json').read_text());banks={n:{'enp23s0':2,'enp21s0':0,'enp25s0':1}[n] for n,_ in pairs};xdp={n:dict(ifindex=i+5,prog_id=0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0) for i,n in enumerate(sorted(banks))};stats=dict(rx_errors=0,rx_missed_errors=0,tx_errors=0)
  class Group:
   def __init__(self):self.members={}
   def start(self,n,cmd,lease,env):
    events.append(('start',n))
    if fault=='launch' and self.members:raise RuntimeError('Second launch failed')
    self.members[n]=dict(process=Proc(),ready=False,owned=dict(program_id=123+len(self.members),ifindex=xdp[n]['ifindex']+(1 if fault=='ownership' else 0)),deadline_ns=duration_ns,finished=False,acked=False,output='')
    xdp[n]['prog_id']=self.members[n]['owned']['program_id']
   def attached(self):return {n:m['process'].poll() is None and m['ready'] for n,m in self.members.items()}
   def pump(self,timeout=0):
    clock[0]+=100_000_000
    for n,m in self.members.items():
     m['ready']=fault!='not-ready'
     if fault=='receiver-death':m['process'].rc=3
     if clock[0]>=duration_ns:m['finished']=True;m['finished_observed_ns']=clock[0]
   def ack_all(self,b):
    events.append(('ack','all'))
    if fault=='ack':raise OSError('ACK pipe failed')
    for n,m in self.members.items():
     assert b.ack(n,clock[0]);m['acked']=True;m['process'].rc=0
     seq=dict(sequence_status='PASS_SEQUENCES',expected=count,unique=count-1 if fault=='sequence' else count,missing=1 if fault=='sequence' else 0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0,foreign=0)
     rx=dict(status='PASS_RX_PROBE',zero_copy=True,statistics_valid=True,cleanup_ok=True,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0,packets=count)
     m['output']=json.dumps(seq)+'\n'+json.dumps(rx)
   def close(self):
    events.append(('close','all'))
    for n,m in self.members.items():
     if m['process'].rc is None:m['process'].rc=-15
     if fault not in ('leftover','foreign','detach-fail'):xdp[n]['prog_id']=0
     if fault=='foreign':xdp[n]['prog_id']=999
   def evidence(self):return {n:{k:v for k,v in m.items() if k!='process'}|dict(rc=m['process'].poll()) for n,m in self.members.items()}
  group=Group()
  class Ops:
   def preflight(self,pairs,values):
    events.append(('preflight','all'))
    if fault=='preflight':raise RuntimeError('Preflight failed')
    result=copy.deepcopy(dict(bank_map=banks,xdp=xdp))
    if fault=='existing':result['xdp']['enp21s0']['prog_id']=998;xdp['enp21s0']['prog_id']=998
    return result
   def command(self,*args):return ['fake-native'],0,{}
   def snapshot(self,g,b,phase):
    def capture(*args,**kwargs):
     events.append(('snapshot',phase));clock[0]+=3_000_000_000
     if fault==phase:raise RuntimeError('Snapshot failed')
     fpga=copy.deepcopy(fixture)
     if kd07:fpga['version']=7
     if phase=='final':
      for bank in banks.values():fpga['packets'][-1]['banks'][bank]['counters']['checked_eof']+=count
      if fault=='overflow':fpga['packets'][-1]['banks'][0]['counters']['fifo_overflow']+=1
     return dict(status='CAPTURED_GROUP_ATTACHED_NOT_CONSERVATION_SIGNOFF',fpga=fpga,nic={n:stats for n in xdp})
    return acquire_phase(b,None,0,'unused',phase,g.attached,now=lambda:clock[0],capture_fn=capture)
   def generate(self,*args):
    events.append(('generator','one'));clock[0]+=(10 if profile==PROFILE else 1)*1_000_000_000
    return dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='duplex' if len(pairs)==2 else 'cycle',pairs=[list(p) for p in pairs],count=count,size_without_fcs=size,requested_pps=pps,generator_results={n+'@kasli':('Result: OK: 1000000(c1+d999999) usec, '+str(count-1 if fault=='generator' else count)+' ('+str(size)+'byte,0frags)\n1000pps errors: 0') for n in banks})
   def inspect(self,n):events.append(('inspect',n));return copy.deepcopy(xdp[n])
   def detach(self,n,owner):
    events.append(('detach',n));assert xdp[n]['prog_id']==owner
    if fault=='detach-fail':raise RuntimeError('Owned detach failed')
    xdp[n]['prog_id']=0
   def final_ready(self):return fault!='pcs'
   def final_policy(self,before):return fault!='policy'
   def pktgen_absent(self):return fault!='pktgen'
  r=execute_group(Ops(),group,pairs,profile=profile,now=lambda:clock[0],cancelled=lambda:fault=='cancel')
  return r,events
 def test_success(self):
  r,e=self.case();self.assertEqual(r['status'],'PASS_GROUP_RX_TRIAL');self.assertEqual(sum(k=='generator' for k,_ in e),1);self.assertEqual([p for k,p in e if k=='snapshot'],['baseline','final']);self.assertEqual(len(r['reviews']),2)
 def test_cycle_success(self):
  r,e=self.case(pairs=(('enp23s0','enp21s0'),('enp21s0','enp25s0'),('enp25s0','enp23s0')));self.assertEqual(r['status'],'PASS_GROUP_RX_TRIAL');self.assertEqual(len(r['reviews']),3)
 def test_failures_cleanup(self):
  for fault in ('preflight','existing','launch','ownership','not-ready','receiver-death','baseline','generator','final','ack','sequence','overflow','pcs','policy','pktgen','cancel','foreign','detach-fail'):
   with self.subTest(fault=fault):
    r,e=self.case(fault);self.assertNotEqual(r['status'],'PASS_GROUP_RX_TRIAL');self.assertIn(('close','all'),e)
    if fault in ('preflight','existing','cancel'):self.assertFalse(any(k=='start' for k,_ in e))
    if fault in ('baseline','not-ready','ownership','receiver-death','launch'):self.assertFalse(any(k=='generator' for k,_ in e))
    if fault in ('final','generator','baseline'):self.assertFalse(any(k=='ack' for k,_ in e))
    if fault=='foreign':self.assertFalse(any(k=='detach' for k,_ in e));self.assertEqual(r['status'],'FAIL_GROUP_CLEANUP_RETAIN_LEASES')
 def test_generator_group_records(self):
  values=dict(count=1000,size=60,pps=1000)
  for pairs in (PAIRS,(('enp21s0','enp23s0'),('enp23s0','enp25s0'),('enp25s0','enp21s0'))):
   record=dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='duplex' if len(pairs)==2 else 'cycle',pairs=[list(p) for p in pairs],count=1000,size_without_fcs=60,requested_pps=1000,generator_results={src+'@kasli':'Result: OK: 1000000(c1+d999999) usec, 1000 (60byte,0frags)\n1000pps errors: 0' for src,_ in pairs})
   self.assertTrue(generator_group_check(record,pairs,values))
   for fault in ('errors','missing','foreign','mode'):
    r=copy.deepcopy(record)
    if fault=='errors':k=next(iter(r['generator_results']));r['generator_results'][k]=r['generator_results'][k].replace('errors: 0','errors: 1')
    if fault=='missing':r['generator_results'].pop(next(iter(r['generator_results'])))
    if fault=='foreign':k=next(iter(r['generator_results']));r['generator_results']['enp0s31f6@kasli']=r['generator_results'].pop(k)
    if fault=='mode':r['mode']='single'
    with self.subTest(topology=len(pairs),fault=fault),self.assertRaises(ValueError):generator_group_check(r,pairs,values)
 def test_owned_leftover_recovered(self):
  r,e=self.case('leftover');self.assertEqual(r['status'],'PASS_GROUP_RX_TRIAL');self.assertEqual(sum(k=='detach' for k,_ in e),2)
if __name__=='__main__':unittest.main(verbosity=2)
