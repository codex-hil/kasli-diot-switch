"""Mocked I/O tests of existing native lifecycle; no device/process operations."""
import unittest
from run_afxdp_probe import lifecycle
EMPTY=dict(ifindex=5,prog_id=0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0)
def attached(owner):return dict(EMPTY,prog_id=owner,drv_prog_id=owner)
class Lifecycle(unittest.TestCase):
 def test_existing_owner_never_launches(self):
  def forbidden(*a):raise AssertionError('Must not touch existing owner')
  self.assertEqual(lifecycle(lambda:attached(99),forbidden,forbidden)['status'],'REJECT_EXISTING_OR_UNKNOWN_XDP')
 def test_crash_cleanup_own_only(self):
  states=iter([EMPTY,attached(42),EMPTY]);calls=[]
  r=lifecycle(lambda:next(states),lambda:dict(rc=1,timeout=False,interrupted=False,output='OWNERSHIP_CANDIDATE 42 5\n'),lambda owner:calls.append(owner) or dict(rc=0))
  self.assertEqual(calls,[42]);self.assertEqual(r['status'],'FAIL_TEST_RESTORED')
 def test_foreign_owner_not_removed(self):
  states=iter([EMPTY,attached(99),attached(99)]);calls=[]
  # Native helper must atomically compare current owner42vs99 and reject.
  r=lifecycle(lambda:next(states),lambda:dict(rc=1,timeout=True,interrupted=False,output='OWNERSHIP_CANDIDATE 42 5\n'),lambda owner:calls.append(owner) or dict(rc=1))
  self.assertEqual(calls,[42]);self.assertEqual(r['status'],'FAIL_RESTORATION')
 def test_partial_startup_no_guessed_cleanup(self):
  states=iter([EMPTY,attached(99),attached(99)])
  def forbidden(*a):raise AssertionError('No known owner')
  r=lifecycle(lambda:next(states),lambda:dict(rc=1,timeout=False,interrupted=False,output=''),forbidden)
  self.assertEqual(r['status'],'FAIL_RESTORATION')
 def test_unknown_postcleanup(self):
  states=iter([EMPTY,attached(42)])
  r=lifecycle(lambda:next(states),lambda:dict(rc=1,timeout=False,interrupted=False,output='OWNERSHIP_CANDIDATE 42 5\n'),lambda owner:dict(rc=0))
  self.assertEqual(r['status'],'FAIL_RESTORATION_UNKNOWN')
if __name__=='__main__':unittest.main()
