"""Versioned pre-load whole-window qualifier; final traffic path unchanged."""
import json,sys
from kd09_cycle_station_io import StationIO
from kd09_cycle_baseline_window import qualify
from afxdp_fanin_live import raw_window
from afxdp_trial_checks import nic_stats
from plan_ekf_quiesce import NICS
class SettlingStationIO(StationIO):
 def capture(self,label,budget_ns,owners):
  if label not in ('baseline','final') or budget_ns!=6_000_000_000 or set(owners)!=set(NICS):raise ValueError('Closed shared capture required')
  end=self.now()+budget_ns;start=self.now();self.capture_index+=1
  def left():
   remaining=end-self.now()
   if remaining<=0:raise TimeoutError('Whole shared capture6s budget exhausted')
   return remaining
  def attached(n):
   x=self.inspect(n,min(left(),2_000_000_000))
   if {x[k] for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id') if x[k]}!={owners[n]}:raise ValueError('Foreign/missing owner during capture')
   return x['ifindex']
  indexes={n:attached(n) for n in NICS}
  path=self.c.directory/f'cycle-{label}-{self.capture_index}-kd9.json'
  self.tool([sys.executable,str(self.scripts/'capture_panel_counters.py'),'--lock-fd','0','--duration','3','--version','9','--output',str(path)],left())
  capture=json.loads(path.read_text())
  if label=='baseline':
   raw=bytes.fromhex(qualify(capture)['raw_last_hex'])
  else:raw=raw_window(capture,9)[-1]
  nic={}
  for n in NICS:
   stats=nic_stats(self.tool(['ethtool','-S',n],min(left(),2_000_000_000)))
   if attached(n)!=indexes[n]:raise ValueError('NIC identity changed during shared capture')
   nic[n]=dict(stats=stats,owned=owners[n],ifindex=indexes[n],monotonic_ns=self.now())
  left()
  return dict(raw_hex=raw.hex(),nic=nic,started_ns=start,ended_ns=self.now(),budget_ns=budget_ns)
