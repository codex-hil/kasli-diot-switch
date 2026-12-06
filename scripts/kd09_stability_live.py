"""Strict read-only three-sample EKF collector with90s command budget.
No mutation selection. Existing frozen helpers read inventory/profile files only.
"""
import json,sys,time
from pathlib import Path
from kd09_disconnected_live import LiveCollector
from kd09_disconnected_io import management_snapshot
from ekf_nm_profiles import PROFILE_FIELDS
from ekf_quiesce_transaction import durable_write
from plan_ekf_quiesce import NICS

def read_only(args,base,directory):
 if args[:3]==['nmcli','-t','-f']:
  return (len(args)==7 and args[3]=='GENERAL' and args[4:6]==['device','show'] and args[6] in NICS) or (len(args)==7 and args[3]==PROFILE_FIELDS and args[4:6]==['connection','show'])
 if args==['ip','-j','route','get','192.168.2.107']:return True
 if args[:6]==['ip','-j','-d','link','show','dev'] and len(args)==7:return args[-1] not in NICS and '/' not in args[-1]
 if len(args)==7 and args[:6]==[sys.executable,str(base/'collect_ekf_isolation_preflight.py'),'--execute','--lock-fd','0','--output']:
  return Path(args[6]).parent==directory and Path(args[6]).name.endswith('-inventory.json')
 return False
class StabilityCollector(LiveCollector):
 def __init__(self,directory,lease_fd=0):
  super().__init__(directory,lease_fd);self.deadline=time.monotonic_ns()+90_000_000_000
 def bounded(self,args,lease,timeout):
  if not read_only(args,self.base,self.directory):raise ValueError('Command forbidden by readonly stability collector')
  remaining=(self.deadline-time.monotonic_ns())/1e9-2
  if remaining<=0:raise TimeoutError('Whole observation command budget exhausted')
  return super().bounded(args,lease,min(timeout,remaining))
 def wait_until(self,target):
  if target>=self.deadline-2_000_000_000:raise TimeoutError('Insufficient observation budget')
  left=(target-time.monotonic_ns())/1e9
  if left>0:time.sleep(left)
 def observe(self,label):
  if label not in ('stability-0','stability-1','stability-2'):raise ValueError('Exactlythreeclosedlabels')
  inv,nm=self.inventory(label);r=json.loads(self.run(['ip','-j','route','get',self.peer]))
  if len(r)!=1 or not isinstance(r[0].get('dev'),str) or r[0]['dev'] in NICS:raise ValueError('Independent management route required')
  mgmt=management_snapshot(r,json.loads(self.run(['ip','-j','-d','link','show','dev',r[0]['dev']])))
  result=dict(inventory=inv,nm=nm,profiles=self.profiles(),management=mgmt,monotonic_ns=time.monotonic_ns());durable_write(self.directory/(label+'.json'),result);return result
 def save(self,result):durable_write(self.directory/'stability-result.json',result)
