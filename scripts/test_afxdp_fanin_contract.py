#!/usr/bin/env python3
"""Synthetic offline plan/sequence/counter controls; no hardware callbacks."""
from copy import deepcopy
from afxdp_fanin_contract import plan,conservation,snapshot_check
from afxdp_fanin_barrier import FaninBarrier
from panel_pktgen_calibrate import validate,pairs_for
P=plan('fanin-overload-100','enp23s0','enp21s0');SOURCES=[s for s,_ in P['pairs']];BANKS={'enp23s0':2,'enp25s0':1}
def snap(gen,values):
 from afxdp_fanin_contract import RX_ERRORS
 return {'tx_overflow':{'kind':'lifetime64','valid':True,'generation':gen,'values':values},'rx':dict(kind='lifetime64',valid=True,generations=[gen]*3,frames=[1000,1000+(100 if gen==8 else 0),1000+(100 if gen==8 else 0)],first_fault=[0]*3,errors=[dict.fromkeys(RX_ERRORS,0) for _ in range(3)])}
def generator(p=P):
 return dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='fanin',pairs=[list(x) for x in p['pairs']],count=100,size_without_fcs=1514,requested_pps=p['values']['pps'],generator_cpu_assignment=[dict(source=s,cpu=i) for i,s in enumerate(SOURCES)],generator_results={s+'@kasli':'started: 100us stopped: 1400us\nerrors: 0\nResult: OK: 1300 usec, 100 (1514byte,0frags)' for s in SOURCES})
def streams(unique=50):return {s:dict(unique=unique,missing=100-unique,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0) for s in SOURCES}
def to_final():
 b=FaninBarrier(P);b.preflight(dict(rx_lifetime64=True,tx_overflow_lifetime64=True),0);b.ready(42,20_000_000_000,dict.fromkeys(SOURCES,1),1)
 b.baseline(snap(7,[0,0,0]),True,3_000_000_000);b.generation_start(True,4_000_000_000);b.generated(generator(),4_100_000_000);b.finished(42,True,20_000_000_001);b.final(snap(8,[100,0,0]),True,23_000_000_000);return b
b=to_final();assert b.ack(42,True,23_100_000_000)==b'A';r=b.grade(streams(),[0,100,100],BANKS,True,23_200_000_000);assert r['missing']==100 and b.state=='DONE'
for profile in ('fanin-control-100','fanin-overload-100'):
 p=plan(profile,'enp23s0','enp21s0');validate('enp23s0','enp21s0',100,1514,p['values']['pps'],profile,'fanin');assert pairs_for('fanin','enp23s0','enp21s0')==p['pairs']
 if profile=='fanin-control-100':assert conservation(p,streams(100),[0,100,100],[0,0,0],BANKS)['missing']==0
for label,action in [
 ('missing-TX-capability',lambda:FaninBarrier(P).preflight({'rx_lifetime64':True},0)),
 ('early-ACK',lambda:FaninBarrier(P).ack(42,True,0)),
 ('wrong-ACK-owner',lambda:to_final().ack(99,True,23_000_000_000)),
 ('late-ACK',lambda:to_final().ack(42,True,30_000_000_000)),
 ('detached-before-ACK',lambda:to_final().ack(42,False,23_000_000_000)),
 ('stale-TX-generation',lambda:snapshot_check(snap(7,[0,0,0]),snap(7,[0,0,0]))),
 ('consumed-not-lifetime-counter',lambda:snapshot_check({'tx_overflow':dict(kind='read-consume8',valid=True,generation=7,values=[0,0,0])},snap(8,[100,0,0]))),
 ('wrong-overflow-attribution',lambda:conservation(P,streams(),[0,100,100],[99,0,0],BANKS)),
 ('excess-background',lambda:conservation(P,streams(),[17,100,100],[100,0,0],BANKS)),
 ('starved-source',lambda:conservation(P,streams(0),[0,100,100],[200,0,0],BANKS)),
 ('generator-without-closed-profile',lambda:validate('enp23s0','enp21s0',100,1514,80000,None,'fanin'))]:
 try:action()
 except ValueError:pass
 else:raise AssertionError(label)
 print('PASS rejected '+label)
b=to_final();b.ack(42,True,23_000_000_000)
try:b.ack(42,True,23_000_000_001)
except ValueError:pass
else:raise AssertionError('duplicate ACK')
for fault in ('queue','budget','clock','counter-reset','cleanup','generator','overlap'):
 b=FaninBarrier(P)
 try:
  b.preflight(dict(rx_lifetime64=True,tx_overflow_lifetime64=True),1)
  b.ready(42,20_000_000_000,{SOURCES[0]:1,SOURCES[1]:2} if fault=='queue' else dict.fromkeys(SOURCES,1),2)
  b.baseline(snap(7,[1,0,0] if fault=='counter-reset' else [0,0,0]),True,3_000_000_000)
  b.generation_start(True,0 if fault=='clock' else 4_000_000_000)
  g=generator()
  if fault=='generator':g['count']=99
  if fault=='overlap':g['generator_results'][SOURCES[1]+'@kasli']='started: 1500us stopped: 2800us\nerrors: 0\nResult: OK: 1300 usec, 100 (1514byte,0frags)'
  b.generated(g,8_000_000_000 if fault=='budget' else 4_100_000_000);b.finished(42,True,20_000_000_001)
  b.final(snap(8,[0,0,0] if fault=='counter-reset' else [100,0,0]),True,23_000_000_000);b.ack(42,True,23_100_000_000)
  b.grade(streams(),[0,100,100],BANKS,fault!='cleanup',23_200_000_000)
 except ValueError:pass
 else:raise AssertionError(fault)
 assert b.state=='FAILED';print('PASS rejected sequence fault '+fault)
print('PASS synthetic fan-in sequencing/conservation; KD04 RX-only capability correctly blocks admission')

for bad in (None,{}, {'tx_overflow':dict(kind='lifetime64',valid=True,generation=1,values=None)}, {'tx_overflow':dict(kind='lifetime64',valid=True,generation=True,values=[0,0,0])}):
 try:snapshot_check(bad,snap(2,[0,0,0]))
 except ValueError:pass
 else:raise AssertionError('malformed TX schema')
for badplan in ({},dict(P,pairs=[]),dict(P,values=dict(count=101,size=1514,pps=80000))):
 try:FaninBarrier(badplan)
 except ValueError:pass
 else:raise AssertionError('noncanonical plan')
print('PASS malformed TX schemas and noncanonical plan controls')

b=FaninBarrier(P);b.preflight(dict(rx_lifetime64=True,tx_overflow_lifetime64=True),0);b.ready(42,20_000_000_000,dict.fromkeys(SOURCES,1),1)
try:b.baseline({'tx_overflow':snap(7,[0,0,0])['tx_overflow']},True,3_000_000_000)
except ValueError:assert b.state=='FAILED'
else:raise AssertionError('TX without validated RX admitted')
print('PASS RX validation required before generator and ACK')
