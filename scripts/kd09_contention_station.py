"""Leased station commands for the closed contention candidate; no CLI."""
import json,sys
from kd09_cycle_station_io import StationIO as Base
from afxdp_trial_checks import nic_stats
from kd09_contention_observation import NICS

class StationIO(Base):
 def capture_contention(self,label,deadline_ns,owner):
  if label not in ('baseline','pressure','recovery') or type(owner) is not int or owner<=0:
   raise ValueError('Closed capture/owner required')
  start=self.now()
  if type(deadline_ns) is not int or deadline_ns<=start:raise ValueError('Capture deadline expired')
  deadline_ns=min(deadline_ns,start+3900000000)
  self.capture_index+=1
  def left():
   value=deadline_ns-self.now()
   if value<=0:raise TimeoutError('Contention capture deadline')
   return value
  def attached(name):
   r=self.inspect(name,min(left(),1000000000));expected=owner if name=='enp21s0' else 0
   if r['ifindex']!=NICS[name] or r['prog_id']!=expected or r['drv_prog_id']!=expected or r['skb_prog_id'] or r['hw_prog_id']:
    raise ValueError('Unexpected NIC attachment/identity')
  for n in NICS:attached(n)
  path=self.c.directory/f'contention-{label}-{self.capture_index}-kd9.json'
  self.tool([sys.executable,str(self.scripts/'capture_panel_counters.py'),'--lock-fd','0','--duration','3','--version','9','--output',str(path)],left())
  capture=json.loads(path.read_text());nic={}
  for n in NICS:
   stats=nic_stats(self.tool(['ethtool','-S',n],min(left(),1000000000)))
   attached(n);nic[n]=dict(stats=stats,ifindex=NICS[n],owned=owner if n=='enp21s0' else 0,monotonic_ns=self.now())
  left()
  return dict(capture=capture,nic=nic,started_ns=start,ended_ns=self.now(),deadline_ns=deadline_ns)
