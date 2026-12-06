import copy,tempfile,unittest
from pathlib import Path
import test_kd09_fixture_policy_v2 as fixture
from kd09_fixture_transaction_v2 import execute
class Model:
 def __init__(self,fault=None):self.before,self.after=fixture.V2().inputs();self.t=0;self.fault=fault;self.applied=[];self.undone=[]
 def observe(self,label):
  self.t+=1;o=copy.deepcopy(self.after if label.startswith('restored') else self.before);o['catalog_phase']=label;o['monotonic_ns']=self.t*1_000_000_000
  if self.fault=='missing' and label=='baseline1':o.pop('configured_profiles')
  if self.fault=='hash' and label.startswith('restored'):o['profiles'][next(iter(o['profiles']))]='0'*64
  if self.fault=='unknown' and label.startswith('restored'):
   old=next(iter(o['nm']['profiles']));new='00000000-0000-0000-0000-000000000001';record=o['nm']['profiles'].pop(old);record['stdout']=record['stdout'].replace(old,new);o['nm']['profiles'][new]=record
   for n in ('enp21s0','enp23s0','enp25s0'):o['nm'][n]['stdout']=o['nm'][n]['stdout'].replace(old,new)
  return o
 def apply(self,a):
  self.applied.append(a)
  if self.fault=='timeout' and len(self.applied)==3:raise TimeoutError('ambiguouswrite')
 def undo(self,a):
  self.undone.append(a)
  if self.fault=='undo' and len(self.undone)==1:raise OSError('undo')
 def quiet(self):return True
 def observe_only(self):return {'pass':self.fault!='observer','traffic_generated':False}
 def stop(self):return False
 def save(self,r):self.result=r
class Transaction(unittest.TestCase):
 def case(self,f):
  b=Model(f)
  with tempfile.TemporaryDirectory() as t:r=execute(b,Path(t)/'journal')
  self.assertEqual(b.undone,list(reversed(b.applied)));return r
 def test_known_inactive_activates_after_restore(self):
  r=self.case(None);self.assertEqual(r['status'],'PASS_FIXTURE_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED');self.assertFalse(r['exact_runtime_restored']);self.assertEqual(len(r['restore_observations']),2)
 def test_faults(self):
  for f in ('hash','unknown','undo','observer','timeout'):
   with self.subTest(fault=f):
    r=self.case(f);self.assertFalse(r['status'].startswith('PASS'));self.assertEqual(r['retain_leases'],f in ('hash','unknown','undo'))
 def test_missing_catalog_no_mutation(self):
  b=Model('missing')
  with tempfile.TemporaryDirectory() as t,self.assertRaises(ValueError):execute(b,Path(t)/'journal')
  self.assertFalse(b.applied)
if __name__=='__main__':unittest.main()
