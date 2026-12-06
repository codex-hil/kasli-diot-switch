#!/usr/bin/env python3
"""Synthetic time/I/O backend only: never opens a socket or touches hardware."""
from functools import reduce
from operator import xor
from afxdp_fanin_contract import plan
from afxdp_fanin_executor import execute,CleanupUnknown
P=plan('fanin-overload-100','enp23s0','enp21s0');S=[s for s,_ in P['pairs']];BANKS={'enp23s0':2,'enp25s0':1}
def wire(gen,final=False):
    b=bytearray(b'KD\x05'+bytes([gen,7,128]));b+=gen.to_bytes(4,'little')*4
    for p in range(3):b+=(100 if final and p in (1,2) else 0).to_bytes(8,'little')+bytes(64)
    for v in (100 if final else 0,0,0,0):b+=v.to_bytes(8,'little')
    b.append(reduce(xor,b,0));return bytes(b)
class Fake:
    def __init__(self,fault=None):self.fault=fault;self.t=0;self.calls=[];self.cancelled=False;self.acked=False
    def now(self):return self.t
    def assert_lease(self):self.calls.append('lease');return self.fault!='lease'
    def assert_static(self):self.calls.append('static')
    def capture_packet(self,label):
        self.calls.append(label)
        if label=='baseline':self.t=3_000_000_000
        if label=='final':self.t=23_000_000_000
        if self.fault==label:raise ValueError('Injected capture failure')
        if self.fault=='latefinal' and label=='final':self.t=30_000_000_000
        return wire(2 if label=='final' else 1,label=='final')
    def queue_proofs(self,p):self.calls.append('proofs');return {S[0]:1,S[1]:2 if self.fault=='queue' else 1}
    def start_receiver(self,p,queues):
        self.calls.append('start');self.t=1_000_000_000
        if self.fault=='start':raise ValueError('Partial launch failed')
        return {'owned':42,'deadline':20_000_000_000}
    def attached(self,owned):assert owned==42;return self.fault!='detached'
    def generate(self,p):
        self.calls.append('generate');self.t=7_000_000_001 if self.fault=='budget' else 5_000_000_000
        return {'status':'CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF','cleanup':'owned pktgen module unloaded','mode':'fanin','pairs':[list(x) for x in p['pairs']],'count':100,'size_without_fcs':1514,'requested_pps':80000,'generator_cpu_assignment':[{'source':s,'cpu':i} for i,s in enumerate(S)],'generator_results':{s+'@kasli':'started: 100us stopped: 1400us\nerrors: 0\nResult: OK: 1300 usec, 100 (1514byte,0frags)' for s in S}}
    def wait_finished(self):self.calls.append('finished');self.t=20_000_000_000;return {'owned':43 if self.fault=='owner' else 42}
    def write_private_ack(self,owner,token):
        assert owner==42 and token==b'A' and self.calls[-1]=='final';self.calls.append('ack');self.acked=True
    def receive_results(self):
        self.calls.append('results')
        if self.fault=='result':raise ValueError('Bad native result')
        return {s:dict(unique=50,missing=50,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0) for s in S}
    def cleanup_owned(self):self.calls.append('cleanup');return self.fault!='cleanup'
    def cancel_owned(self):self.calls.append('cancel');self.cancelled=True;return self.fault!='cleanup'
for fault in (None,'lease','preflight','queue','start','baseline','detached','budget','owner','final','latefinal','result','cleanup'):
    b=Fake(fault)
    try:result=execute(P,b,BANKS)
    except (ValueError,CleanupUnknown) as e:
        assert fault is not None
        assert isinstance(e,CleanupUnknown)==(fault=='cleanup')
        assert b.acked==(fault in ('result','cleanup'))
        assert b.cancelled==('start' in b.calls)
        if fault in ('lease','preflight','queue'):assert 'start' not in b.calls
    else:
        assert fault is None and result['status']=='PASS_EXACT_FANIN_ACCOUNTING'
        assert b.calls==['lease','static','preflight','proofs','start','baseline','generate','finished','final','ack','results','cleanup','static']
    print('PASS synthetic executor',fault or 'success')
