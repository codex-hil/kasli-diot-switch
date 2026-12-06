"""Attached recovery component; NOT hardware-admitted until full runner qualification.

Uses existing native receiver/binary/deadlines. No attach/detach/reset operations.
"""
import json,sys
from kd09_parallel_trace_backend import RxSpacingPressureBackend
from kd09_attached_probe import probe,SOURCES
from kd09_attached_recovery_budget import admit,PROBE_BUDGET_NS
from kd09_recovery_interval import validate
from assemble_panel_rx_spacing_trace import from_capture
from afxdp_fanin_contract import plan,snapshot_check
from kd09_fanin_provider import snapshot

class AttachedRecoveryBackend(RxSpacingPressureBackend):
 def _context(self,owned,native_deadline_ns):
  if self.uart_version!=9 or self.p!=plan('fanin-overload-100','enp23s0','enp21s0'):raise ValueError('Closed KD09 pressure/recovery profile required')
  t=self.receiver.transcript
  if t.owned!=owned or t.deadline!=native_deadline_ns or self.attached(owned) is not True:raise ValueError('Actual native owner/deadline mismatch')
 def _probe(self,owned,phase):
  r=probe(self.lease,owned,self.attached,phase)
  if r.get('status')!='PASS_TWO_ATTACHED_L2_PROBES' or r.get('phase')!=phase or r.get('owned')!=owned:raise ValueError('Bad attached probe evidence')
  if not 0<=r['ended_ns']-r['started_ns']<=PROBE_BUDGET_NS or len(r['cases'])!=2:raise ValueError('Bad probe count/budget')
  for src,c in zip(SOURCES,r['cases']):
   if c['source']!=src or c['destination']!='enp21s0' or c['size_without_fcs']!=60 or len(bytes.fromhex(c['sent_hex']))!=60 or c['received_hex']!=[c['sent_hex']]:raise ValueError('Bad byte-exact kernel probe')
  return r
 def after_baseline(self,*,owned,native_deadline_ns,baseline_raw):
  self._context(owned,native_deadline_ns)
  if baseline_raw!=self.rx_spacing_before:raise ValueError('Actual settled pressure baseline required')
  # Arm before calibration so its duration consumes the existing10s observer
  # window, without moving the observer end closer to the20s native deadline.
  self.arm_history(self.p)
  ready=self.history_capture.ready
  if ready['end_ns']+300_000_000>native_deadline_ns or self.now()+PROBE_BUDGET_NS+3_000_000_000>ready['end_ns']:raise ValueError('Insufficient history reserve before calibration')
  self.calibration=self._probe(owned,'calibration')
  self.save('recovery-calibration.json',dict(self.calibration,scope='Two known calibration frames INCLUDED in bounded pressure RX accounting; pressure generation follows calibration'))
 def generate(self,p):
  if not hasattr(self,'calibration'):raise ValueError('Kernel calibration missing')
  return self.generate_armed(p)
 def capture_packet(self,label):
  raw=super().capture_packet(label)
  if label=='baseline':self.recovery_baseline_observed_ns=self.now()
  if label=='final':self.recovery_pressure_final_raw=raw
  return raw
 def before_ack(self,*,owned,native_deadline_ns,pressure_before_raw,pressure_after_raw):
  self._context(owned,native_deadline_ns)
  if pressure_after_raw!=getattr(self,'recovery_pressure_final_raw',None) or pressure_before_raw!=self.rx_spacing_before:raise ValueError('Actual attached pressure snapshots required')
  drops=snapshot_check(snapshot(pressure_before_raw),snapshot(pressure_after_raw))
  if drops[0]<=0 or any(drops[1:]):raise ValueError('Positive congested-output pressure required before recovery')
  history=from_capture(json.loads((self.directory/self.history_filename).read_text()))
  if history!=json.loads((self.directory/'history-assembled.json').read_text()):raise ValueError('Frozen history reference mismatch')
  calibrated=hasattr(self,'calibration') and self.calibration['owned']==owned and self.calibration['started_ns']>=self.recovery_baseline_observed_ns
  budget=admit(native_deadline_ns,self.now(),stage='FINAL_CAPTURED',owned=owned,observed_owner=owned,attached=True,probe_calibrated=calibrated,complete_history=True)
  self.save('recovery-admission.json',budget)
  r=self._probe(owned,'recovery')
  if self.now()+4_000_000_000>budget['latest_phase_finish_ns']:raise ValueError('Insufficient UART budget after recovery probe')
  target=self.directory/'recovery-final-kd9.json'
  self.tool([sys.executable,str(self.base/'capture_panel_counters.py'),'--lock-fd','0','--duration','3','--version','9','--output',str(target)],4)
  self._context(owned,native_deadline_ns)
  finished_ns=self.now()
  if finished_ns>budget['latest_phase_finish_ns']:raise ValueError('Recovery exceeded original ACK reserve')
  capture=json.loads(target.read_text());interval=validate(pressure_after_raw,capture,history)
  self.save('attached-recovery.json',dict(status='PASS_TWO_FRAME_ATTACHED_RECOVERY_BEFORE_ACK',calibration=self.calibration,probe=r,interval=interval,admission=budget,finished_ns=finished_ns,scope='Pressure grade still separately required after ACK; cleanup can subsequently reset link/history'))
