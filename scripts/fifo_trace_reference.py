"""Offline reference contract for a proposed passive trace, NOT gateware.
Records already-qualified local input-clock events; no wire/CDC model here.
"""
from dataclasses import dataclass
@dataclass(frozen=True)
class Event:
 cycle:int
 kind:str
 free:int
 pending:int
 allocating:int
 return_credit:bool=False
class Trace:
 def __init__(self,depth=64):
  if type(depth) is not int or depth not in (8,16,32,64):raise ValueError('Bounded power-of-two depth required')
  self.depth=depth;self.reset()
 def reset(self):self.rows=[];self.wrapped=False;self.frozen=False;self.failure=None;self.last=-1
 def take(self,event,*,provisional_failure=False,rejected_commit=False,revert=False):
  if self.frozen:return
  if not isinstance(event,Event) or type(event.cycle) is not int or not self.last<=event.cycle<2**64:raise ValueError('Monotonic local64 timestamp required')
  if event.kind not in ('start','commit','revert','return','first_unsafe'):raise ValueError('Qualified local event required')
  if any(type(v) is not int or not 0<=v<=512 for v in (event.free,event.pending,event.allocating)):raise ValueError('4KiB/W8 conservative credit range')
  if type(event.return_credit) is not bool or any(type(v) is not bool for v in (provisional_failure,rejected_commit,revert)):raise ValueError('Explicit boolean flags required')
  if rejected_commit and revert:raise ValueError('Commit and revert mutually exclusive')
  self.last=event.cycle
  if provisional_failure and self.failure is None:self.failure=event
  self.rows.append(event)
  if len(self.rows)>self.depth:self.rows.pop(0);self.wrapped=True
  if revert:self.failure=None
  if rejected_commit:self.frozen=True
 def read(self):return dict(events=tuple(self.rows),wrapped=self.wrapped,frozen=self.frozen,first_unsafe=self.failure)
