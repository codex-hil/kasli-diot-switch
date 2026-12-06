"""One fresh FPGA capture plus all NICs while every group RX remains attached."""
import json,time,sys
from pathlib import Path
from afxdp_traffic_admission import NICS
from afxdp_trial_checks import fpga_counters,nic_stats

class GroupLinkNotReady(RuntimeError):pass

def validate_group_fpga(fpga):
 # Check the original records, never replace link masks to manufacture readiness.
 if fpga.get('status')!='VALID_COUNTER_PACKETS' or fpga.get('sequence_gaps')!=0 or fpga.get('generations_advance') is not True or len(fpga.get('packets',[]))<2:raise ValueError('Incomplete FPGA telemetry')
 keys={'checked_eof','phy_error_cause','crc_error_cause','final_revert','fifo_overflow'}
 version=fpga.get('version',2)
 if type(version) is not int or version not in (2,3,4,7):raise ValueError('Unsupported FPGA protocol')
 if version==7:
  from afxdp_fanin_live import raw_window,LinkNotReady
  try:raw_window(fpga,7)
  except LinkNotReady as exc:raise GroupLinkNotReady(str(exc)) from exc
 if version in (3,4,7):
  from panel_counter_window import validate
  if not validate(fpga['packets'],version):raise ValueError('Invalid diagnostic conservation/window')
  keys|={'reject_data_only','reject_metadata_only','reject_both'}
 for packet in fpga['packets']:
  if packet.get('valid') is not True or packet.get('error')!=0 or type(packet.get('link_mask')) is not int or not 0<=packet['link_mask']<=7:raise ValueError('Invalid FPGA telemetry')
  banks=packet.get('banks',[])
  if len(banks)!=3:raise ValueError('Incomplete FPGA bank telemetry')
  for i,bank in enumerate(banks):
   counters=bank.get('counters',{})
   if bank.get('port')!=i or set(counters)!=keys or any(type(v) is not int or v<0 for v in counters.values()):raise ValueError('Invalid FPGA counter schema')
 if any(p['link_mask']!=7 for p in fpga['packets']):raise GroupLinkNotReady('Valid telemetry, group links not ready')
 # KD07 raw_window validates within-capture epochs; comparing a window to
 # itself would incorrectly demand cross-window progress generation advance.
 if version!=7:fpga_counters(fpga,fpga)

def snapshot_group(watch,lease,interfaces,directory,label,attached,deadline_ns,*,now=time.monotonic_ns,cancelled=lambda:False,version=2):
 if type(version) is not int or version not in (2,3,4,7):raise ValueError('Unsupported requested FPGA protocol')
 interfaces=tuple(interfaces)
 if len(interfaces) not in (2,3) or len(set(interfaces))!=len(interfaces) or not set(interfaces)<=NICS:raise ValueError('Unique dedicated duplex/cycle NICs required')
 if type(deadline_ns) is not int:raise ValueError('Integer acquisition deadline required')
 root=Path(directory);report_path=root/(label+'-group.json');capture=root/(label+'-fpga.json')
 if capture.exists():raise ValueError('Fresh capture required')
 report=dict(status='GROUP_SNAPSHOT_IN_PROGRESS',interfaces=list(interfaces),deadline_ns=deadline_ns,fpga_capture=str(capture),nic={})
 with report_path.open('x') as f:json.dump(report,f)
 last=[-1]
 def check():
  stamp=now()
  if type(stamp) is not int or stamp<last[0] or stamp<0:raise RuntimeError('Clock regression')
  last[0]=stamp
  if cancelled() or stamp>=deadline_ns:raise RuntimeError('Snapshot cancelled/deadline expired')
  states=attached()
  if not isinstance(states,dict) or set(states)!=set(interfaces) or any(v is not True for v in states.values()):raise RuntimeError('Group receiver detached/missing')
  return stamp
 def save():report_path.write_text(json.dumps(report,indent=2)+'\n')
 def run(args,limit):
  stamp=check();r=watch(args,lease,min(limit,(deadline_ns-stamp)/1e9),stop=cancelled);check()
  if r['rc'] or r['timeout'] or r['interrupted']:raise RuntimeError('Group snapshot command failed: '+str(args))
  return r
 try:
  report['started_monotonic_ns']=check();save()
  run([sys.executable,str(Path(__file__).with_name('capture_panel_counters.py')),'--lock-fd','0','--duration','3','--output',str(capture),'--version',str(version)],5)
  fpga=json.loads(capture.read_text());report['fpga']=fpga;save()
  if fpga.get('version',2)!=version:raise ValueError('Captured FPGA protocol differs from request')
  validate_group_fpga(fpga)
  for interface in sorted(interfaces):
   started=check();r=run(['ethtool','-S',interface],2)
   (root/(label+'-'+interface+'-nic.log')).write_text(r['output'])
   report['nic'][interface]=nic_stats(r['output']);report.setdefault('nic_intervals',{})[interface]=dict(started_ns=started,finished_ns=check());save()
  report['finished_monotonic_ns']=check();report['status']='CAPTURED_GROUP_ATTACHED_NOT_CONSERVATION_SIGNOFF';report['scope']='One shared FPGA and sequential per-NIC reads; not atomic, no generator start or teardown ACK performed';save();return report
 except Exception as exc:
  report.update(status='GROUP_LINK_NOT_READY' if isinstance(exc,GroupLinkNotReady) else 'FAIL_GROUP_SNAPSHOT',error=str(exc));save();raise

def acquire_phase(barrier,watch,lease,directory,phase,attached,*,now=time.monotonic_ns,cancelled=lambda:False,capture_fn=snapshot_group,baseline_windows=3,baseline_reserve_s=4,version=2):
 """Connect group capture to barrier; never starts traffic or sends ACK."""
 try:
  members={p[1] for p in barrier.pairs}
  if type(baseline_windows) is not int or baseline_windows not in (3,4) or (baseline_windows==4 and len(members)!=3):raise ValueError('Only three-port cycle may request four baseline windows')
  if type(baseline_reserve_s) is not int or baseline_reserve_s not in (4,13) or (baseline_reserve_s==13 and (len(members)!=3 or baseline_windows!=4)):raise ValueError('Sustained reserve requires explicit cycle windows')
  if phase=='baseline':
   if barrier.state!='READY' or set(barrier.ready)!=members:raise RuntimeError('All ready required before baseline capture')
   deadline=min(barrier.ends.values())-baseline_reserve_s*1_000_000_000
  elif phase=='final':
   if barrier.state!='DRAIN' or set(barrier.finished)!=members:raise RuntimeError('All finished required before final capture')
   deadline=min(barrier.finished.values())+9_000_000_000 # Reserve1s for ACKs.
  else:raise ValueError('Unknown shared snapshot phase')
  windows=[]
  for attempt in range(baseline_windows if phase=='baseline' else 1):
   label=phase if attempt==0 else phase+'-window'+str(attempt)
   if phase=='baseline' and (cancelled() or deadline-now()<=3_000_000_000):raise RuntimeError('Insufficient time for fresh group window')
   try:
    report=capture_fn(watch,lease,sorted(members),directory,label,attached,deadline,now=now,cancelled=cancelled,**({'version':version} if version!=2 else {}))
    windows.append(dict(label=label,status=report.get('status')));break
   except GroupLinkNotReady:
    windows.append(dict(label=label,status='GROUP_LINK_NOT_READY'))
    if phase!='baseline' or attempt==baseline_windows-1:raise
  report['readiness_windows']=windows
  valid=report.get('status')=='CAPTURED_GROUP_ATTACHED_NOT_CONSERVATION_SIGNOFF' and set(report.get('nic',{}))==members and not cancelled()
  states=attached();alive=isinstance(states,dict) and set(states)==members and all(v is True for v in states.values())
  accepted=barrier.baseline_complete(now(),alive,valid) if phase=='baseline' else barrier.final_complete(now(),alive,valid)
  if not accepted:raise RuntimeError('Snapshot/barrier admission failed')
  return report
 except Exception:
  barrier.fail('Shared snapshot phase failed: '+phase);raise
