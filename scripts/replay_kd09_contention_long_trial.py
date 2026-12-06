"""Independent stored trial replay only; does not certify V2 fixture/leases/proofs.
Never trusts executor PASS as evidence of raw/native accounting.
"""
import json
from pathlib import Path
from kd09_contention_long_generator import normalize
from kd09_contention_long_contract import plan,grade
from kd09_contention_long_transcript import Transcript
from kd09_contention_observation import interval,recovery,nics
from kd09_cycle_baseline_window import qualify
from kd09_contention_long_deadlines import post_pressure
from kd09_sustained_contract import integer

def replay(directory):
 d=Path(directory)
 def read(name):return json.loads((d/name).read_text())
 result=read('trial-result.json');ready=read('native-ready.json')
 if result.get('generator_parser_version')!=2:raise ValueError('Separate V2 parser receipt required')
 for value in ready.values():integer(value)
 owner=ready['owned'];deadline=ready['deadline_ns']
 intent=read('start-intent.json');argv=intent['argv']
 if not isinstance(argv,list) or len(argv)!=10 or Path(argv[0]).name!='afxdp_rx_contention_long' or argv[1:3]!=['--execute-contention-long-v1','enp21s0'] or argv[3] not in ('1','2') or argv[4:]!=['35000','800000','800000','1514','00:c0:88:01:f6:42','00:c0:88:01:f6:44']:raise ValueError('Exact long native start intent required')
 integer(intent['started_ns'])
 if not 35000000000<=deadline-intent['started_ns']<=38000000000:raise ValueError('Long native RX duration/startup mismatch')
 events=read('baseline-events.json')
 if not isinstance(events,list) or not 1<=len(events)<=4:raise ValueError('Bounded baseline history required')
 for i,event in enumerate(events):
  if event!={'attempt':i,'status':'STABLE' if i==len(events)-1 else 'LINK_NOT_READY'}:raise ValueError('Changed baseline attempt history')
  data=read(f'baseline-{i}.json')
  if i==len(events)-1:qualify(data['capture']);baseline=data
  else:
   from afxdp_fanin_live import LinkNotReady
   try:qualify(data['capture'])
   except LinkNotReady:pass
   else:raise ValueError('Rejected baseline was not LinkNotReady')
 pressure=read('pressure.json');after=read('recovery.json');probe=read('recovery-probes.json')
 for c in (baseline,pressure,after):
  for k in ('started_ns','ended_ns','deadline_ns'):integer(c[k])
  if not c['started_ns']<c['ended_ns']<=c['deadline_ns'] or c['deadline_ns']-c['started_ns']>3900000000:raise ValueError('Capture timing invalid')
 if not baseline['ended_ns']<=result['generator_started_ns']<result['generator_ended_ns']<=deadline<=pressure['started_ns']:
  raise ValueError('Pressure/generator/RX ordering invalid')
 admission=post_pressure(pressure['deadline_ns']-3900000000,deadline,owned=owner,observed_owner=owner,attached=True,stage='FINISHED_ATTACHED')
 if pressure['ended_ns']>admission['pressure_capture_deadline_ns'] or after['ended_ns']>admission['recovery_capture_deadline_ns']:
  raise ValueError('Capture exceeded original ACK budget')
 if not pressure['ended_ns']<=probe['started_ns']<probe['ended_ns']<=after['started_ns'] or probe['ended_ns']-probe['started_ns']>750000000:
  raise ValueError('Recovery timing invalid')
 if probe.get('status')!='PASS_TWO_ATTACHED_L2_PROBES' or probe.get('phase')!='recovery' or type(probe.get('owned')) is not int or probe['owned']!=owner:raise ValueError('Probe receipt invalid')
 g=normalize(read('generator.json'),result['generator_started_ns'],result['generator_ended_ns'])
 counters=interval(baseline['capture'],pressure['capture']);recovery(pressure['capture'],after['capture'])
 nics(baseline['nic'],pressure['nic'],owner);nics(pressure['nic'],after['nic'],owner)
 stored=read('native-transcript.json')
 if stored.get('eof_observed') is not True:raise ValueError('Actual EOF receipt missing')
 checks=read('owner-checks.json')
 if not isinstance(checks,list) or len(checks)<4:raise ValueError('Owner observation history required')
 times=[]
 for check in checks:
  integer(check['started_ns']);times.append(check['started_ns']);x=check['inspection']
  if x!={'ifindex':5,'prog_id':owner,'drv_prog_id':owner,'skb_prog_id':0,'hw_prog_id':0}:raise ValueError('Foreign/missing native owner')
 if any(b<=a for a,b in zip(times,times[1:])) or not after['ended_ns']<=times[-1]<=stored['ack_ns']:raise ValueError('PreACK owner timing mismatch')
 t=Transcript();lines=stored['lines']
 if not isinstance(lines,list) or len(lines)!=8:raise ValueError('Exactly eight native protocol lines required')
 for line in lines[:4]:t.feed(line)
 if t.owned!=owner or t.deadline!=deadline:raise ValueError('Native ready identity mismatch')
 integer(stored['ack_ns'])
 if not after['ended_ns']<=stored['ack_ns']<=admission['private_ack_deadline_ns']:raise ValueError('ACK timing invalid')
 t.ack(owner)
 for line in lines[4:]:t.feed(line)
 sequences=t.finish(stored['returncode'])
 probes=[{k:c[k] for k in ('source','sent_hex','received_hex')} for c in probe['cases']]
 accounting=grade(plan(),generators=g,streams=sequences,recovery=probes,**counters)
 if accounting!=result.get('accounting'):raise ValueError('Stored accounting differs from independent replay')
 return dict(status='REPLAYED_CONTENTION_TRIAL_ONLY_NOT_WHOLE_SIGNOFF',accounting=accounting,
             scope='Source-proof/calibration files, owner command receipts/EOF, frozen manifest, quiet window, V2 restoration and lease release still require whole reviewer')
