"""Explicitly synthetic serialized archive generator, never hardware evidence."""
import json
from functools import reduce
from operator import xor
from decode_panel_rx_spacing import decode
from kd09_contention_observation import NICS
from kd09_contention_contract import SOURCES,grade,plan
from kd09_contention_generator import PROFILE,normalize

def capture(g,counts,drops):
 frames=[]
 for n in (g,g+1):
  b=bytearray(1371);b[:6]=b'KD\x09'+bytes([n%256,7,128])
  for off in range(6,34,4):b[off:off+4]=n.to_bytes(4,'little')
  for port,count in enumerate(counts):b[34+port*72:42+port*72]=count.to_bytes(8,'little')
  b[250:258]=drops.to_bytes(8,'little');b[282:290]=drops.to_bytes(8,'little')
  for port in range(3):
   b[410+port*64:418+port*64]=(n*1000000).to_bytes(8,'little')
   off=1058+port*104;b[off]=128;b[off+4:off+8]=n.to_bytes(4,'little')
  b[603]=5;b[-1]=reduce(xor,b[:-1],0);frames.append(bytes(b))
 return dict(version=9,status='VALID_COUNTER_PACKETS',native_counter_window_valid=True,
             rx_spacing_transport_valid=True,raw_hex=b''.join(frames).hex(),packets=[decode(b) for b in frames])

def build(p):
 p.mkdir(exist_ok=True)
 def save(n,v):(p/n).write_text(json.dumps(v))
 def obs(g,counts,drops,start,end,deadline):
  nic={n:dict(owned=42 if n=='enp21s0' else 0,ifindex=i,monotonic_ns=end,
       stats=dict(rx_errors=0,rx_missed_errors=0,tx_errors=0,rx_packets=sum(counts))) for n,i in NICS.items()}
  return dict(capture=capture(g,counts,drops),nic=nic,started_ns=start,ended_ns=end,deadline_ns=deadline)
 save('baseline-0.json',obs(1,[0,0,0],0,1000000000,4000000000,4900000000))
 save('baseline-events.json',[dict(attempt=0,status='STABLE')])
 save('pressure.json',obs(3,[0,100000,100000],90000,21000000000,24000000000,24900000000))
 save('recovery.json',obs(5,[0,100001,100001],90000,24500000000,27500000000,28400000000))
 save('native-ready.json',dict(owned=42,deadline_ns=21000000000))
 save('owner-checks.json',[dict(started_ns=t,inspection=dict(ifindex=5,prog_id=42,drv_prog_id=42,skb_prog_id=0,hw_prog_id=0)) for t in (4000000000,21000000000,24000000000,27500000000)])
 text='started: 1000000us stopped: 2250000us\nerrors: 0\nResult: OK: 1250000(c1000000+d250000) usec, 100000 (1514byte,0frags)'
 generator=dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',profile=PROFILE,mode='fanin',pairs=[[s,'enp21s0'] for s in SOURCES],count=100000,size_without_fcs=1514,requested_pps=80000,generator_cpu_assignment=[dict(source=s,cpu=i) for i,s in enumerate(SOURCES)],generator_results={'/proc/net/pktgen/'+s+'@kasli':text for s in SOURCES})
 save('generator.json',generator);probes=[];lines=['OWNERSHIP_CANDIDATE 42 5','RX_DEADLINE_NS 21000000000','READY_ZERO_COPY','RX_FINISHED_ATTACHED'];streams={}
 for i,(s,mac) in enumerate(zip(SOURCES,('00c08801f642','00c08801f644'))):
  f='00c08801f640'+mac+'88b5'+'00'*46;probes.append(dict(source=s,sent_hex=f,received_hex=[f]))
  row=dict(expected=100000,unique=55000,missing=45000,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0);streams[s]=row
  lines.append(json.dumps(dict(row,source_index=i,source_mac=':'.join(mac[j:j+2] for j in range(0,12,2)),foreign=0)))
 lines += [json.dumps(dict(two_source_status='INCOMPLETE',integrity=True,both_progress=True,missing=90000,unclaimed_foreign=0,unclaimed_wrong_source=0,unclaimed_malformed=0)),json.dumps(dict(status='OBSERVED_TWO_SOURCE_RX',stage='pre_detach_snapshot',zero_copy=True,packets=110000,bytes=166540000,malformed=0,statistics_valid=True,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0,cleanup_ok=True))]
 save('native-transcript.json',dict(lines=lines,returncode=0,ack_ns=27600000000,eof_observed=True))
 save('recovery-probes.json',dict(status='PASS_TWO_ATTACHED_L2_PROBES',phase='recovery',owned=42,started_ns=24000000000,ended_ns=24500000000,cases=probes))
 accounting=grade(plan(),generators=normalize(generator,4100000000,5600000000),streams=streams,rx_delta=[0,100000,100000],tx_delta=[90000,0,0],link_reset_clean=True,recovery=probes)
 save('trial-result.json',dict(generator_started_ns=4100000000,generator_ended_ns=5600000000,accounting=accounting))
