"""Bounded pre-load settling model, no live wiring or hardware authorization.
Backend.capture must archive every raw observation before raising LinkNotReady;
qualify must inspect a complete fresh window, never a sliced transition tail.
"""
from afxdp_fanin_live import LinkNotReady
from kd09_cycle_deadlines import admit
CAPTURE_NS=6_000_000_000

def settle(b,ends,owners):
 events=[]
 def record(event):events.append(event);b.save_settling(list(events))
 for attempt in range(4):
  if b.cancelled():raise RuntimeError('Cancelled during pre-load settling')
  if b.owners()!=owners:raise ValueError('Owner lost during settling')
  now=b.now()
  # Reserve complete capture AND unchanged generator/drain budget.
  admit(ends,now+CAPTURE_NS,owners)
  record(dict(attempt=attempt,status='CAPTURE_INTENT',started_ns=now))
  try:observation=b.capture(attempt,CAPTURE_NS,owners)
  except LinkNotReady as error:
   record(dict(attempt=attempt,status='LINK_NOT_READY',ended_ns=b.now(),error=repr(error)))
   if b.now()-now>CAPTURE_NS:raise TimeoutError('Failed capture exceeded whole budget')
   continue
  if b.now()-now>CAPTURE_NS:raise TimeoutError('Whole baseline capture exceeded budget')
  if b.cancelled() or b.owners()!=owners:raise ValueError('Cancelled/owner lost after capture')
  # Any CRC/schema/counter/history error is fatal, not eligible for recapture.
  b.qualify(observation)
  admit(ends,b.now(),owners)
  record(dict(attempt=attempt,status='STABLE_BASELINE_ADMITTED',ended_ns=b.now()))
  return observation
 raise ValueError('Four pre-load observations exhausted; no generator admission')
