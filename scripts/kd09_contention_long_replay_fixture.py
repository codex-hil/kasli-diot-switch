"""Serialized synthetic long contention evidence, never a physical result."""
import json
from kd09_contention_replay_fixture import build as short_build,capture
from kd09_contention_long_contract import plan,grade,SOURCES,FIELDS
from kd09_contention_long_generator import normalize,PROFILE

def generator():
 text='Current:\n     pkts-sofar: 800000  errors: 0\n     started: 1000000us stopped: 11000000us idle: 8000000us\nResult: OK: 10000000(c2000000+d8000000) usec, 800000 (1514byte,0frags)\n  80000pps 968Mb/sec (968960000bps) errors: 0\n'
 return dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',profile=PROFILE,mode='fanin',pairs=[[s,'enp21s0'] for s in SOURCES],count=800000,size_without_fcs=1514,requested_pps=80000,generator_cpu_assignment=[dict(source=s,cpu=i) for i,s in enumerate(SOURCES)],generator_results={'/proc/net/pktgen/'+s+'@kasli':text for s in SOURCES})
def build(p):
 short_build(p)
 def read(n):return json.loads((p/n).read_text())
 def save(n,r):(p/n).write_text(json.dumps(r))
 save('start-intent.json',dict(started_ns=1000000000,argv=['/synthetic/afxdp_rx_contention_long','--execute-contention-long-v1','enp21s0','1','35000','800000','800000','1514','00:c0:88:01:f6:42','00:c0:88:01:f6:44']))
 save('generator.json',generator());save('native-ready.json',dict(owned=42,deadline_ns=36000000000))
 for name,g,counts,drop,start,end,deadline in [('pressure.json',3,[0,800000,800000],720000,36000000000,39000000000,39900000000),('recovery.json',5,[0,800001,800001],720000,39500000000,42500000000,43400000000)]:
  r=read(name);r.update(capture=capture(g,counts,drop),started_ns=start,ended_ns=end,deadline_ns=deadline)
  for n in r['nic'].values():n['monotonic_ns']=end;n['stats']['rx_packets']=sum(counts)
  save(name,r)
 r=read('recovery-probes.json');r.update(started_ns=39000000000,ended_ns=39500000000);save('recovery-probes.json',r)
 native=read('native-transcript.json');native['lines'][1]='RX_DEADLINE_NS 36000000000';native['ack_ns']=42600000000;seq={}
 for i in range(2):
  row=json.loads(native['lines'][4+i]);row.update(expected=800000,unique=440000,missing=360000);native['lines'][4+i]=json.dumps(row);seq[SOURCES[i]]={k:row[k] for k in FIELDS}
 row=json.loads(native['lines'][6]);row['missing']=720000;native['lines'][6]=json.dumps(row)
 row=json.loads(native['lines'][7]);row.update(packets=880000,bytes=1332320000);native['lines'][7]=json.dumps(row);save('native-transcript.json',native)
 checks=read('owner-checks.json')
 for row,time in zip(checks,(4000000000,36000000000,39000000000,42500000000)):row['started_ns']=time
 save('owner-checks.json',checks)
 result=read('trial-result.json');result.update(generator_parser_version=2,generator_started_ns=4100000000,generator_ended_ns=14600000000)
 probes=[{k:r[k] for k in ('source','sent_hex','received_hex')} for r in read('recovery-probes.json')['cases']]
 result['accounting']=grade(plan(),generators=normalize(generator(),4100000000,14600000000),streams=seq,rx_delta=[0,800000,800000],tx_delta=[720000,0,0],link_reset_clean=True,recovery=probes);save('trial-result.json',result)
