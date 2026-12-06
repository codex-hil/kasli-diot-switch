#!/usr/bin/env python3
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import ekf_quiesce_transaction as m
class Transaction(unittest.TestCase):
 def case(self,fail_index=None,after_effect=False,undo_fail=None,quiet=True,test_ok=True,cancel_after=None,interrupt=False):
  values=[0]*12;applied=[];undone=[]
  with tempfile.TemporaryDirectory() as d:
   journal=Path(d)/'journal.json';plan=dict(actions=[dict(index=i) for i in range(12)])
   def apply(a):
    i=a['index'];on_disk=json.loads(journal.read_text());self.assertEqual(on_disk['attempts'][-1],dict(index=i,status='INTENT'))
    applied.append(i)
    if i==fail_index and not after_effect:raise TimeoutError('Ambiguous timeout before effect')
    values[i]=1
    if i==fail_index:
     if interrupt:raise KeyboardInterrupt
     raise TimeoutError('Ambiguous timeout after effect')
   def undo(a):
    i=a['index'];undone.append(i)
    if i==undo_fail:raise OSError('Undo failed')
    values[i]=0
   def test():
    self.assertTrue(all(x==1 for x in values));return dict(pass_=test_ok,**{'pass':test_ok})
   result=m.run_transaction(plan,journal,apply,undo,lambda:quiet,test,lambda:all(x==0 for x in values),stop=lambda:cancel_after is not None and len(applied)>=cancel_after)
   recorded=json.loads(journal.read_text());self.assertEqual(recorded['status'],result['status'])
   return result,applied,undone,values
 def test_success(self):
  r,a,u,v=self.case();self.assertEqual(r['status'],'PASS_CALLBACK_TRANSACTION_RESTORED');self.assertEqual(u,list(reversed(a)));self.assertEqual(v,[0]*12)
 def test_every_apply_failure_before_and_after_effect(self):
  for i in range(12):
   for after in (False,True):
    with self.subTest(index=i,after=after):
     r,a,u,v=self.case(fail_index=i,after_effect=after);self.assertEqual(r['status'],'FAIL_TEST_RESTORED');self.assertEqual(u,list(reversed(a)));self.assertEqual(u[0],i);self.assertEqual(v,[0]*12)
 def test_undo_failure_continues_other_devices(self):
  r,a,u,v=self.case(undo_fail=8);self.assertEqual(r['status'],'FAIL_RESTORATION');self.assertEqual(len(u),12);self.assertEqual(sum(v),1)
 def test_quiet_admission_failed(self):self.assertEqual(self.case(quiet=False)[0]['status'],'FAIL_TEST_RESTORED')
 def test_test_failure(self):self.assertEqual(self.case(test_ok=False)[0]['status'],'FAIL_TEST_RESTORED')
 def test_cancel(self):
  r,a,u,v=self.case(cancel_after=3);self.assertEqual(a,[0,1,2]);self.assertEqual(u,[2,1,0]);self.assertEqual(v,[0]*12)
 def test_keyboard_interrupt_after_mutation(self):self.assertEqual(self.case(fail_index=4,after_effect=True,interrupt=True)[0]['status'],'FAIL_TEST_RESTORED')
 def test_existing_journal_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'journal';p.write_text('existing')
   with self.assertRaises(FileExistsError):m.run_transaction({},p,None,None,None,None,None)
   self.assertEqual(p.read_text(),'existing')
 def test_initial_journal_failure_no_mutation(self):
  called=[]
  with tempfile.TemporaryDirectory() as d,patch.object(m,'durable_write',side_effect=OSError('disk failed')):
   r=m.run_transaction(dict(actions=[{}]),Path(d)/'journal',lambda a:called.append(a),lambda a:called.append(a),lambda:True,lambda:{'pass':True},lambda:True)
  self.assertEqual(called,[]);self.assertEqual(r['status'],'FAIL_JOURNAL_RESTORED')
 def test_journal_failure_after_apply_still_rolls_back(self):
  original=m.durable_write;writes=[0];values=[0];undone=[]
  def write(path,state):
   writes[0]+=1
   if writes[0] in (3,5):raise OSError('journal unavailable after mutation')
   return original(path,state)
  with tempfile.TemporaryDirectory() as d,patch.object(m,'durable_write',side_effect=write):
   r=m.run_transaction(dict(actions=[{}]),Path(d)/'journal',lambda a:values.__setitem__(0,1),lambda a:(undone.append(True),values.__setitem__(0,0)),lambda:True,lambda:{'pass':True},lambda:values[0]==0)
  self.assertEqual(values,[0]);self.assertEqual(undone,[True]);self.assertEqual(r['status'],'FAIL_JOURNAL_RESTORED')
if __name__=='__main__':unittest.main(verbosity=2)
