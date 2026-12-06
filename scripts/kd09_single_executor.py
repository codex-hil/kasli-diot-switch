"""Backend-driven bounded sequence; no live backend/CLI/device operations.
Backend must enforce device leases, identities, private pipes, monotonic time,
source queue proof, generator statistics and atomic owned-only cancellation.
"""
from kd09_single_transcript import Transcript
from kd09_sustained_contract import plan,admit,grade
from kd09_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import validated_rx_delta,snapshot_check
from afxdp_fanin_executor import CleanupUnknown

def execute(p,b):
 if p!=plan(p.get('profile'),reviewed_1s=True):raise ValueError('Changed closed plan')
 started=clean=False
 receipt=dict(status="IN_PROGRESS",profile=p["profile"],started=False,cleanup_confirmed=False)
 try:
  if b.assert_lease() is not True:raise ValueError('Device leases required')
  b.assert_static();snapshot(b.capture_packet('preflight'))
  proof=b.queue_proof(p)
  if proof['queue'] not in (1,2) or type(proof['queue']) is not int:raise ValueError('Qualified source queue required')
  t=Transcript(p,proof['ifindex'])
  started=True;receipt["started"]=True
  for line in b.start_receiver(p,proof):t.feed(line)
  if t.state!='READY':raise ValueError('Partial receiver startup')
  before=b.capture_packet('baseline');snapshot(before)
  admission=admit(p,now_ns=b.now(),deadline_ns=t.deadline,owned=t.owned,observed_owner=b.owner(),baseline_settled=True,queue=proof['queue'],native_sha256=b.native_sha256())
  receipt["admission"]=admission
  generated=b.generate(p,admission)
  receipt["generator"]=generated
  if b.now()>admission['latest_generator_end_ns'] or b.owner()!=t.owned:raise ValueError('Generator late or receiver owner lost')
  t.feed(b.wait_finished())
  if t.state!='FINISHED' or b.now()<t.deadline or b.owner()!=t.owned:raise ValueError('Premature finish/foreign owner')
  after=b.capture_packet('final');rx=validated_rx_delta(snapshot(before),snapshot(after));tx=snapshot_check(snapshot(before),snapshot(after));d=diagnostics_delta(before,after)
  receipt.update(rx_delta=rx,tx_delta=tx,diagnostics=d)
  link_clean=not any(r['counter_deltas'][k] for r in d['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles'))
  t.ack(observed_owner=b.owner(),now_ns=b.now());receipt["ack_ns"]=t.ack_ns
  b.write_private_ack(t.owned);receipt["ack_written"]=True
  lines,rc=b.receive_results()
  for line in lines:t.feed(line)
  receipt.update(native_lines=lines,native_returncode=rc)
  receiver=t.finish(rc);receipt["receiver"]=receiver
  clean=b.cleanup_owned() is True;receipt["cleanup_confirmed"]=clean
  if not clean:raise CleanupUnknown('Native cleanup unknown; retain all leases')
  b.assert_static()
  result=grade(p,generator=generated,receiver=receiver,rx_delta=rx,tx_delta=tx,source_bank=proof['source_bank'],link_reset_clean=link_clean)
  b.save('single-result.json',dict(result=result,diagnostics=d,admission=admission,ack_ns=t.ack_ns))
  receipt.update(status="PASS",result=result)
  return result
 except BaseException as error:
  receipt.update(status="CLEANUP_UNKNOWN_RETAIN_LEASES" if isinstance(error,CleanupUnknown) else "FAIL",error=repr(error))
  if started and not clean:
   try:cancelled=b.cancel_owned() is True
   except BaseException as e:
    receipt.update(status="CLEANUP_UNKNOWN_RETAIN_LEASES",cancellation_error=repr(e))
    raise CleanupUnknown('Cancellation failed; retain all leases') from e
   receipt['cancellation_confirmed']=cancelled
   if not cancelled:
    receipt['status']='CLEANUP_UNKNOWN_RETAIN_LEASES'
    raise CleanupUnknown('Cancellation unknown; retain all leases') from error
  raise
 finally:
  # Preserve failures as well as successes, after bounded cleanup. A receipt
  # write failure must never replace a cleanup-unknown exception.
  import sys
  pending=sys.exc_info()[1]
  try:b.save('single-execution.json',receipt)
  except BaseException as journal_error:
   if pending is None:raise
   if hasattr(pending,'add_note'):pending.add_note('Execution receipt write failed: '+repr(journal_error))
