"""Explicit leased station I/O; no CLI/automatic hardware admission.
Collector constructor enforces host/USB/NIC identity; outer runner owns all leases.
"""
import json,sys,time
from pathlib import Path
from kd09_quiet_observer import QuietObserver
from afxdp_fanin_live import raw_window
from afxdp_trial_checks import nic_stats
from plan_ekf_quiesce import NICS
class StationIO:
 def __init__(self,collector,probe,*,cancelled=lambda:False):
  self.c=collector;self.probe=Path(probe);self.scripts=collector.base;self.lease=collector.lease;self.cancelled=cancelled;self.capture_index=0
 def now(self):return time.monotonic_ns()
 def assert_lease(self):self.c.check_lease();return True
 def policy(self):self.assert_lease();QuietObserver(self.c).policy()
 def tool(self,argv,timeout_ns):
  self.assert_lease()
  if self.cancelled():raise RuntimeError('Cycle cancelled before command')
  if type(timeout_ns) is not int or not 0<timeout_ns<=45_000_000_000:raise ValueError('Bounded integer command budget required')
  started=self.now();r=self.c.bounded(argv,self.lease,timeout_ns/1e9)
  if r['rc'] or r['timeout'] or r['interrupted'] or self.now()-started>timeout_ns:raise RuntimeError('Station command failed/deadline exceeded')
  return r['output']
 def inspect(self,dst,timeout_ns=2_000_000_000):
  if dst not in NICS:raise ValueError('Dedicated NIC only')
  r=json.loads(self.tool([str(self.probe),'--inspect',dst],timeout_ns))
  if type(r.get('ifindex')) is not int or r['ifindex']<=0 or any(type(r.get(k)) is not int or r[k]<0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):raise ValueError('XDP inspection schema invalid')
  return r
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
  raw=raw_window(json.loads(path.read_text()),9)[-1];nic={}
  for n in NICS:
   stats=nic_stats(self.tool(['ethtool','-S',n],min(left(),2_000_000_000)))
   if attached(n)!=indexes[n]:raise ValueError('NIC identity changed during shared capture')
   nic[n]=dict(stats=stats,owned=owners[n],ifindex=indexes[n],monotonic_ns=self.now())
  left()
  return dict(raw_hex=raw.hex(),nic=nic,started_ns=start,ended_ns=self.now(),budget_ns=budget_ns)
 def verify_cleanup(self):
  for n in NICS:
   r=self.inspect(n)
   if any(r[k] for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):return False
  if Path('/proc/net/pktgen').exists():return False
  path=self.c.directory/'cycle-cleanup-ready.json'
  self.tool([sys.executable,str(self.scripts/'wait_panel_ready.py'),'--lock-fd','0','--version','9','--output',str(path)],45_000_000_000)
  self.policy();return True
