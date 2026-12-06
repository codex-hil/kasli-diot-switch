"""No-traffic diagnostic orchestration; backend must enforce leases and owned I/O.
No generator interface, hardware CLI or automatic hardware admission here.
"""
from afxdp_fanin_executor import CleanupUnknown
from kd09_passive_timeline import analyze

def execute(b):
 observer=native=False;clean=False;receipt=dict(status='FAIL',markers={})
 try:
  b.preflight()
  observer=True;r=b.start_observer()
  if r.get('status')!='PASSIVE_SOCKETS_READY' or not r['ready_ns']<=b.now()<r['end_ns']-12_000_000_000:raise ValueError('Observer readiness/reserve failed')
  receipt['markers']['attach_begin_ns']=b.now();native=True
  ready=b.start_idle_native() # exactly1000ms, no sequence args; no TX engine
  if type(ready['owned']) is not int or ready['owned']<=0 or b.owner()!=ready['owned']:raise ValueError('Native owner mismatch')
  receipt['markers']['ready_ns']=b.now();receipt['owned']=ready['owned'];receipt['deadline_ns']=ready['deadline_ns']
  if not b.now()<ready['deadline_ns']<=b.now()+1_100_000_000:raise ValueError('Bounded1s idle deadline required')
  b.wait_finished()
  if not ready['deadline_ns']<=b.now()<=ready['deadline_ns']+9_000_000_000 or b.owner()!=ready['owned']:raise ValueError('FINISHED/owner/ACK gate failed')
  receipt['markers']['detach_begin_ns']=b.now();b.ack(ready['owned'])
  result=b.native_result()
  if result.get('status')!='PASS_RX_PROBE' or any(result.get(k) is not True for k in ('cleanup_ok','zero_copy','statistics_valid')) or any(type(result.get(k)) is not int or result[k]!=0 for k in ('malformed','rx_dropped','rx_invalid_descs','rx_ring_full')):raise ValueError('Idle native/kernel/cleanup result failed')
  receipt['native']=result
  if b.native_empty() is not True:raise CleanupUnknown('Native residual owner; retain leases')
  clean=True;receipt['markers']['detached_ns']=b.now()
  cap=b.finish_observer();receipt['analysis']=analyze(cap,receipt['markers']);b.postcheck()
  receipt['status']='PASS_IDLE_LIFECYCLE_DIAGNOSTIC_ONLY';return receipt
 finally:
  import sys
  pending=sys.exc_info()[1]
  if pending:receipt['error']=repr(pending)
  if isinstance(pending,CleanupUnknown):receipt['status']='CLEANUP_UNKNOWN_RETAIN_LEASES'
  unknown=[]
  if native and not clean:
   try:
    if b.cancel_native() is not True:unknown.append('native')
   except BaseException:unknown.append('native')
  if observer:
   try:
    if b.cancel_observer() is not True:unknown.append('observer')
   except BaseException:unknown.append('observer')
  if unknown:receipt.update(status='CLEANUP_UNKNOWN_RETAIN_LEASES',unknown=unknown)
  try:b.save(receipt)
  except BaseException as e:
   if pending is None and not unknown:raise
   if pending is not None and hasattr(pending,'add_note'):pending.add_note('Receipt save failed: '+repr(e))
  if unknown:raise CleanupUnknown('Idle diagnostic cleanup unknown: '+','.join(unknown)) from pending
