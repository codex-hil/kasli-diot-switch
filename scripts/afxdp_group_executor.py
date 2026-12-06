"""Bounded duplex/cycle lifecycle with explicit injected hardware operations.
No CLI: a live adapter must provide identity, ownership and cleanup operations.
"""
import json,re,time
from afxdp_group_barrier import Barrier
from afxdp_load_profiles import profile_values
from afxdp_background_review import review,review_sustained
from afxdp_sustained_plan import PROFILE,SUSTAINED_PAIRS,sustained_values
from run_afxdp_probe import empty

def generator_group_check(record,pairs,values):
 if record.get('status')!='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF' or record.get('cleanup')!='owned pktgen module unloaded':raise ValueError('Generator incomplete/unrestored')
 if record.get('mode')!=('duplex' if len(pairs)==2 else 'cycle') or record.get('pairs')!=[list(p) for p in pairs] or record.get('count')!=values['count'] or record.get('size_without_fcs')!=values['size'] or record.get('requested_pps')!=values['pps']:raise ValueError('Generator group tuple mismatch')
 records=record.get('generator_results',{});sources={p[0] for p in pairs};seen=set()
 if len(records)!=len(pairs):raise ValueError('Generator results missing/extra')
 for path,text in records.items():
  source=path.rsplit('/',1)[-1].split('@',1)[0]
  if source not in sources or source in seen:raise ValueError('Generator source result mismatch')
  seen.add(source)
  result=re.findall(r'^Result: OK: .* usec, (\d+) \((\d+)byte,0frags\)$',text,re.M);errors=re.findall(r'errors:\s*(\d+)',text)
  if result!=[(str(values['count']),str(values['size']))] or not errors or any(int(v) for v in errors):raise ValueError('Generator count/size/errors mismatch')
 return True

def review_kd07_group(ops,before,after):
 from afxdp_fanin_live import raw_window
 from kd07_fanin_provider import diagnostics_delta
 from afxdp_trial_checks import fpga_counters
 diagnostic=diagnostics_delta(raw_window(before,7)[-1],raw_window(after,7)[-1])
 ops.save('kd07-diagnostics-delta.json',diagnostic)
 fpga_counters(before,after)
 return diagnostic

def execute_group(ops,group,pairs,profile='sanity',*,now=time.monotonic_ns,cancelled=lambda:False):
 """ops callbacks: preflight, command, snapshot, generate, inspect, detach,
 final_ready, final_policy, pktgen_absent. Caller retains leases until cleanup.
 """
 pairs=tuple(pairs)
 if profile==PROFILE and pairs!=SUSTAINED_PAIRS:raise ValueError('Sustained cycle topology mismatch')
 barrier=Barrier(pairs);values=sustained_values() if profile==PROFILE else profile_values(profile);result=dict(status='FAIL_GROUP',profile=profile,pairs=pairs,scope='Finite concurrent test-sequence RX only; no wire-rate/total-ingress/runtime restoration claim');before=None;spawned=False
 def poll_until(predicate,deadline,allow_exit=False):
  while not predicate():
   if cancelled() or now()>=deadline:raise RuntimeError('Group cancelled/deadline')
   group.pump(.02)
   if not allow_exit and any(m['process'].poll() is not None for m in group.members.values()):raise RuntimeError('Receiver exited early')
  if cancelled():raise RuntimeError('Group cancelled')
 try:
  before=ops.preflight(pairs,values)
  mapping=before['bank_map'];sources={p[0] for p in pairs}
  if set(mapping)!=sources or any(type(v) is not int or v not in range(3) for v in mapping.values()) or len(set(mapping.values()))!=len(mapping):raise ValueError('Independently mapped source banks required')
  for _,dst in pairs:
   if not empty(before['xdp'][dst]):raise RuntimeError('Existing/unknown XDP left untouched')
  if cancelled():raise RuntimeError('Cancelled before launch')
  for src,dst in pairs:
   command,lease,env=ops.command(src,dst,values);group.start(dst,command,lease,env);spawned=True
  poll_until(lambda:all(m['ready'] for m in group.members.values()),now()+10_000_000_000)
  for dst,m in group.members.items():
   if m['owned'] is None or m['owned']['ifindex']!=before['xdp'][dst]['ifindex']:raise RuntimeError('RX ownership identity mismatch')
   if not barrier.receiver_ready(dst,m['deadline_ns'],now()):raise RuntimeError('RX deadline admission failed')
  baseline=ops.snapshot(group,barrier,'baseline');result['baseline_snapshot']=baseline
  if barrier.state!='GENERATING':raise RuntimeError('Baseline barrier not admitted')
  generated=ops.generate(group,pairs,values);result['generator']=generated
  generator_group_check(generated,pairs,values)
  if not barrier.generator_complete(now(),True):raise RuntimeError('Generator barrier failed')
  poll_until(lambda:all(m['finished'] for m in group.members.values()),min(barrier.ends.values())+1_000_000_000)
  for dst,m in sorted(group.members.items(),key=lambda item:item[1]['finished_observed_ns']):
   if not barrier.receiver_finished(dst,m['finished_observed_ns']):raise RuntimeError('Finish barrier rejected')
  final=ops.snapshot(group,barrier,'final');result['final_snapshot']=final
  if baseline['fpga'].get('version',2)==7:
   # Freeze diagnostics before ACK even when subsequent conservation rejects.
   result['kd07_diagnostics']=review_kd07_group(ops,baseline['fpga'],final['fpga'])
  group.ack_all(barrier)
  poll_until(lambda:all(m['process'].poll() is not None for m in group.members.values()),now()+3_000_000_000,allow_exit=True)
  result['receivers']=group.evidence();reviews={}
  for src,dst in pairs:
   e=result['receivers'][dst]
   compatible=dict(status='PASS_SEQUENCES_NOT_THROUGHPUT',sequence_validation_pass=True,run=dict(rc=e['rc'],timeout=False,interrupted=False,finish_called=e['finished'],output=e['output']),stable_snapshots=dict(ack_sent=e['acked'],before=dict(fpga=baseline['fpga'],nic=baseline['nic'][dst]),after=dict(fpga=final['fpga'],nic=final['nic'][dst])))
   reviews[dst]=review_sustained(compatible,mapping[src]) if profile==PROFILE else review(compatible,values['count'],mapping[src])
  result.update(status='PASS_GROUP_RX_PENDING_CLEANUP',reviews=reviews)
 except Exception as exc:result['error']=str(exc);barrier.fail(str(exc))
 finally:
  errors=[]
  try:group.close()
  except Exception as exc:errors.append('Owned process cleanup: '+str(exc))
  result['receivers']=group.evidence();result['cleanup']={}
  # Preflight failure must never cause a foreign XDP cleanup.
  if before is not None:
   for _,dst in pairs:
    try:
     state=ops.inspect(dst);owner=result['receivers'].get(dst,{}).get('owned')
     keys=('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')
     if state.get('ifindex')!=before['xdp'][dst]['ifindex'] or any(type(state.get(k)) is not int or state[k]<0 for k in keys):raise RuntimeError('XDP identity/schema changed')
     if not empty(state) and owner is not None and owner['ifindex']==state['ifindex'] and {state[k] for k in keys if state[k]}=={owner['program_id']}:
      ops.detach(dst,owner['program_id']);state=ops.inspect(dst)
      if state.get('ifindex')!=before['xdp'][dst]['ifindex'] or any(type(state.get(k)) is not int or state[k]<0 for k in keys):raise RuntimeError('XDP identity/schema changed after detach')
     result['cleanup'][dst]=state
     if not empty(state):errors.append(dst+': XDP not empty')
    except Exception as exc:errors.append(dst+': cleanup unknown: '+str(exc))
   for label,callback in (('PCS',ops.final_ready),('static policy',lambda:ops.final_policy(before)),('pktgen',ops.pktgen_absent)):
    try:
     if callback() is not True:errors.append(label+': verification failed')
    except Exception as exc:errors.append(label+': '+str(exc))
  result['cleanup_errors']=errors;result['barrier_events']=barrier.events
  if errors:result['status']='FAIL_GROUP_CLEANUP_RETAIN_LEASES'
  elif result['status']=='PASS_GROUP_RX_PENDING_CLEANUP':result['status']='PASS_GROUP_RX_TRIAL'
 return result
