import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from kd09_disconnected_transaction import execute
from test_kd09_disconnected_restore import ROOT
class Model:
 def __init__(self,fault=None):
  p=ROOT/'evidence/kd09-idle-hardware-v1-2026-10-27/results/idle';self.inv=json.loads((p/'static-0-inventory.json').read_text());self.nm=json.loads((p/'static-0-nm.json').read_text());self.fault=fault;self.t=0;self.applied=[];self.undone=[];self.stopping=False;self.observations=[]
 def observe(self,label):
  self.t+=1;self.observations.append(label);o=dict(monotonic_ns=self.t,inventory=copy.deepcopy(self.inv),nm=copy.deepcopy(self.nm),profiles={'example':'hash'},management=dict(peer='192.168.2.107',route_device='offline-management-example'))
  if label=='restored2' and self.fault=='stale':o['monotonic_ns']-=1
  if label.startswith('restored') and self.fault=='activate':o['nm']['enp21s0']['stdout']=o['nm']['enp21s0']['stdout'].replace('30 (disconnected)','40 (connecting)')
  if label=='restored2' and self.fault=='profile':o['profiles']={'example':'changed'}
  if label=='baseline2' and self.fault=='management':o['management']['route_device']='enp21s0'
  return o
 def apply(self,a):
  self.applied.append(a)
  if len(self.applied)==3 and self.fault=='timeout':raise TimeoutError('ambiguous write')
  if len(self.applied)==3 and self.fault=='cancel':self.stopping=True
 def undo(self,a):
  self.undone.append(a)
  if self.fault=='undo' and len(self.undone)==1:raise OSError('restore failed')
 def quiet(self):return self.fault!='quiet'
 def observe_only(self):return {'pass':self.fault!='observer'}
 def stop(self):return self.stopping
 def save(self,r):self.result=r
class Transaction(unittest.TestCase):
 def test_success(self):
  b=Model()
  with tempfile.TemporaryDirectory() as t:r=execute(b,Path(t)/'journal')
  self.assertEqual(r['status'],'PASS_CALLBACK_TRANSACTION_RESTORED');self.assertFalse(r['retain_leases']);self.assertEqual(b.undone,list(reversed(b.applied)));self.assertEqual(len(r['restore_observations']),2)
 def test_failures(self):
  for f in ('timeout','cancel','quiet','observer','undo','stale','activate','profile'):
   b=Model(f)
   with tempfile.TemporaryDirectory() as t:r=execute(b,Path(t)/'journal')
   with self.subTest(fault=f):
    self.assertFalse(r['status'].startswith('PASS'));self.assertEqual(b.undone,list(reversed(b.applied)))
    self.assertEqual(r['retain_leases'],f in ('undo','stale','activate','profile'))
 def test_management_reject_before_mutation(self):
  b=Model('management')
  with tempfile.TemporaryDirectory() as t,self.assertRaises(ValueError):execute(b,Path(t)/'journal')
  self.assertFalse(b.applied)
 def test_existing_journal(self):
  b=Model()
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'journal';p.write_text('existing')
   with self.assertRaises(FileExistsError):execute(b,p)
  self.assertFalse(b.applied)
 def test_journal_failure_prevents_write(self):
  b=Model()
  with tempfile.TemporaryDirectory() as t,patch('ekf_quiesce_transaction.durable_write',side_effect=OSError('diskfail')):r=execute(b,Path(t)/'journal')
  self.assertFalse(b.applied);self.assertEqual(r['status'],'FAIL_JOURNAL_RESTORED')
if __name__=='__main__':unittest.main()
