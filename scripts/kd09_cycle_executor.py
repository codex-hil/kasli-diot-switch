"""Injected offline lifecycle; no live adapter, CLI or implicit HW authorization.
Backend must journal start intent and cancel only children it actually owns,
including a partial start that raises. Unknown cleanup retains all leases.
"""
from afxdp_sustained_plan import SUSTAINED_PAIRS
from kd09_cycle_deadlines import admit,admit_final
from kd09_cycle_accounting import generator,conservation

def execute(b):
 attempted=[];result=dict(status='FAIL_CYCLE',retain_leases=False);clean=True
 def check():
  if b.cancelled():raise RuntimeError('Cycle cancelled')
 try:
  b.preflight();check();ends={};owners={}
  for src,dst in SUSTAINED_PAIRS:
   check();attempted.append(dst)
   ready=b.start(src,dst)
   ends[dst]=ready['deadline_ns'];owners[dst]=ready['owned']
  b.baseline();check()
  if b.owners()!=owners:raise ValueError('Owner changed before generation')
  admission=admit(ends,b.now(),owners);result['admission']=admission
  started=b.now();record=b.generate(admission);ended=b.now();check()
  result['generator']=generator(record,started,ended)
  if ended>admission['latest_generator_end_ns']:raise ValueError('Late generator/drain budget')
  b.wait_finished(ends);check()
  admit_final(admission,b.now(),b.owners())
  final=b.final_snapshot(admission['final_timeout_ns']);check()
  if b.now()>admission['latest_ack_ns'] or b.owners()!=owners:raise ValueError('Final snapshot/ACK owner deadline')
  # Backend validates raw KD09/native CRC/kernel/NIC and returns independent deltas.
  checked=b.validate_attached(final)
  acknowledged=set()
  for src,dst in SUSTAINED_PAIRS:
   check()
   if b.now()>admission['latest_ack_ns'] or b.ack_owners(acknowledged)!=owners:raise ValueError('ACK owner/time changed')
   b.ack(dst,owners[dst]);acknowledged.add(dst)
  sequences=b.results();check()
  result['accounting']=conservation(sequences,**checked)
  result['status']='PASS_CYCLE_PENDING_CLEANUP'
 except Exception as exc:result['error']=repr(exc)
 finally:
  result['cleanup']={}
  for dst in reversed(attempted):
   try:ok=b.cancel_attempt(dst) is True
   except Exception as exc:ok=False;result['cleanup'][dst]=repr(exc)
   else:result['cleanup'][dst]=ok
   clean=clean and ok
  try:clean=(b.verify_cleanup() is True) and clean
  except Exception as exc:clean=False;result['cleanup_error']=repr(exc)
  result['attempted']=attempted
  if not clean:result.update(status='FAIL_CYCLE_CLEANUP_UNKNOWN',retain_leases=True)
  elif result['status']=='PASS_CYCLE_PENDING_CLEANUP':result['status']='PASS_OFFLINE_CYCLE_LIFECYCLE_ACCOUNTING'
  b.save(result)
 return result
