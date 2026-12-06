"""Offline candidate scope; no device actions or historical verdict rewriting."""
from afxdp_trial_checks import fpga_counters,nic_delta
from run_afxdp_probe import sequence_result

def review(receiver,count,source_bank):
 return _review(receiver,count,source_bank,100000)
def review_sustained(receiver,source_bank):
 return _review(receiver,800000,source_bank,800000)
def _review(receiver,count,source_bank,maximum):
 if type(count) is not int or not 1<=count<=maximum or type(source_bank) is not int or source_bank not in range(3):raise ValueError('Bounded count and independently mapped source bank required')
 if receiver.get('status')!='PASS_SEQUENCES_NOT_THROUGHPUT' or receiver.get('sequence_validation_pass') is not True:raise ValueError('Sequence receiver did not pass')
 run=receiver['run']
 if run.get('rc')!=0 or run.get('timeout') is not False or run.get('interrupted') is not False or run.get('finish_called') is not True:raise ValueError('Incomplete receiver lifecycle')
 import json
 records=[json.loads(line) for line in run['output'].splitlines() if line.startswith('{')]
 if not sequence_result(records,count):raise ValueError('Raw sequence evidence mismatch')
 seq=next(r for r in records if 'sequence_status' in r)
 if type(seq.get('foreign')) is not int or seq['foreign']<0:raise ValueError('Missing foreign frame accounting')
 probes=[r for r in records if r.get('status')=='PASS_RX_PROBE']
 if len(probes)!=1:raise ValueError('Need one probe result')
 probe=probes[0]
 if probe.get('zero_copy') is not True or probe.get('statistics_valid') is not True or probe.get('cleanup_ok') is not True:raise ValueError('Invalid native RX evidence')
 for k in ('malformed','rx_dropped','rx_invalid_descs','rx_ring_full'):
  if type(probe.get(k)) is not int or probe[k]!=0:raise ValueError('RX error: '+k)
 if type(probe.get('packets')) is not int or probe['packets']!=count+seq['foreign']:raise ValueError('RX frame accounting mismatch')
 stable=receiver['stable_snapshots']
 if stable.get('ack_sent') is not True:raise ValueError('Missing final snapshot ACK')
 counters=fpga_counters(stable['before']['fpga'],stable['after']['fpga'])
 if counters[source_bank]['checked_eof']<count:raise ValueError('Mapped FPGA ingress smaller than test count')
 nd=nic_delta(stable['before']['nic'],stable['after']['nic'])
 return dict(status='PASS_OFFLINE_TAGGED_RX_SCOPE_ONLY',test_unique=count,receiver_foreign=seq['foreign'],fpga_delta=counters,source_bank=source_bank,source_ingress_excess_unattributed=counters[source_bank]['checked_eof']-count,other_ingress_unattributed=sum(v['checked_eof'] for i,v in enumerate(counters) if i!=source_bank),nic_delta=nd,scope='Exact test sequence/header RX; aggregate counters include unattributed traffic. No exact total-ingress conservation, configuration restoration or wire-rate qualification.')

def generator_check(generator,src,dst,count,size,pps):
 import re
 if generator.get('status')!='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF' or generator.get('cleanup')!='owned pktgen module unloaded':raise ValueError('Generator did not complete/clean up')
 expected=dict(mode='single',source=src,destination=dst,count=count,size_without_fcs=size,requested_pps=pps,pairs=[[src,dst]])
 if any(generator.get(k)!=v for k,v in expected.items()):raise ValueError('Generator tuple mismatch')
 text=generator.get('generator_result','')
 results=re.findall(r'^Result: OK: .* usec, (\d+) \((\d+)byte,0frags\)$',text,re.M)
 errors=re.findall(r'errors:\s*(\d+)',text)
 if results!=[(str(count),str(size))] or not errors or any(int(e) for e in errors):raise ValueError('Generator sent count/size/errors mismatch')
 return True
