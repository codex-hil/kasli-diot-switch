"""Versioned bounded baseline admission; existing frozen backend unchanged."""
from types import SimpleNamespace
from ekf_quiesce_transaction import durable_write
from kd09_cycle_backend import Backend
from kd09_cycle_settling import settle
class SettlingBackend(Backend):
 def baseline(self):
  ends={d:r['deadline_ns'] for d,r in self.ready.items()};owners=self.owners()
  def capture(attempt,budget,expected):return self.io.capture('baseline',budget,expected)
  wrapper=SimpleNamespace(now=self.now,cancelled=self.cancelled,owners=self.owners,capture=capture,qualify=lambda observation:None,save_settling=lambda events:durable_write(self.directory/'settling-events.json',events))
  # Station subclass must qualify the COMPLETE raw window before returning.
  self.before=settle(wrapper,ends,owners)
  durable_write(self.directory/'baseline.json',self.before)
