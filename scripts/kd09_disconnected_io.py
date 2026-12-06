"""Dependency-injected disconnected adapter. No CLI or automatic live authority.
Use bounded commands/collectors under canonical device leases in future harness.
"""
import json,time
from ekf_quiesce_io import QuiesceIO
from ekf_quiesce_transaction import durable_write
from plan_ekf_quiesce import NICS

def management_snapshot(route,link):
 if not isinstance(route,list) or len(route)!=1 or not isinstance(link,list) or len(link)!=1:raise ValueError('Single management route/link required')
 r,l=route[0],link[0];n=r.get('dev')
 if type(n) is not str or not n or n in NICS or l.get('ifname')!=n or l.get('link_type')!='ether' or l.get('operstate')!='UP' or l.get('master') or l.get('xdp') or not l.get('address') or not l.get('parentdev') or r.get('dst')!='192.168.2.107' or not r.get('prefsrc'):raise ValueError('Unknown/non-independent management path')
 return dict(peer='192.168.2.107',route_device=n,mac=l['address'],pci=l['parentdev'],preferred_source=r['prefsrc'],gateway=r.get('gateway'))

class DisconnectedAdapter:
 def __init__(self,*,run,inventory,profiles,quiet_check,observer,directory,clock=time.monotonic_ns,pause=time.sleep):
  self.run=run;self.inventory=inventory;self.profiles=profiles;self.quiet_check=quiet_check;self.observer=observer;self.directory=directory;self.clock=clock;self.pause=pause;self.last=None;self.management=None;self.cancelled=False;self.io=QuiesceIO(run=run)
 def route(self):
  r=json.loads(self.run(['ip','-j','route','get','192.168.2.107']))
  if len(r)!=1 or r[0].get('dev') in NICS:raise ValueError('Management routed through test NIC')
  n=r[0].get('dev')
  if type(n) is not str or not n:raise ValueError('Management device absent')
  return management_snapshot(r,json.loads(self.run(['ip','-j','-d','link','show','dev',n])))
 def observe(self,label):
  if label not in ('baseline1','baseline2','restored1','restored2'):raise ValueError('Closed observation label')
  if self.last is not None:
   left=1_000_000_000-(self.clock()-self.last)
   if left>0:self.pause(left/1e9)
  inv,nm=self.inventory(label);mgmt=self.route();now=self.clock()
  if self.last is not None and now-self.last<1_000_000_000:raise ValueError('Observation spacing not reached')
  self.last=now
  if self.management is None:self.management=mgmt
  result=dict(inventory=inv,nm=nm,profiles=self.profiles(),management=mgmt,monotonic_ns=now)
  durable_write(self.directory/(label+'.json'),result);return result
 def _management_guard(self):
  if self.management is None or self.route()!=self.management:raise ValueError('Management route/identity changed')
 def apply(self,a):self._management_guard();self.io.execute(a)
 def undo(self,a):self._management_guard();self.io.execute(a,undo=True)
 def quiet(self):self._management_guard();return self.quiet_check() is True
 def observe_only(self):
  self._management_guard();r=self.observer()
  if not isinstance(r,dict) or r.get('traffic_generated') is not False:raise ValueError('No-traffic observer required')
  return r
 def stop(self):return self.cancelled
 def save(self,state):durable_write(self.directory/'disconnected-result.json',state)
