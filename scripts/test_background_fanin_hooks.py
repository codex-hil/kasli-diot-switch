import unittest
from test_kd07_executor_diagnostic_retention import KD07,BANKS
from afxdp_fanin_contract import plan
from afxdp_fanin_executor import execute,CleanupUnknown
class Hooks(unittest.TestCase):
 def test_observer_failure_preserves_receiver_cleanup(self):
  class Backend(KD07):
   def finish_observer(self):
    assert 'cleanup' in self.calls
    self.calls.append('observer-finish');raise ValueError('observer coverage missing')
   def cancel_observer(self):self.calls.append('observer-cancel');return True
  b=Backend()
  with self.assertRaisesRegex(ValueError,'observer coverage'):execute(plan('fanin-control-20k-100','enp23s0','enp21s0'),b,BANKS)
  self.assertIn('observer-finish',b.calls);self.assertEqual(b.calls[-1],'observer-cancel');self.assertTrue(b.acked)
 def test_preflight_also_cancels(self):
  class Backend(KD07):
   def assert_lease(self):raise ValueError('no lease')
   def cancel_observer(self):self.calls.append('observer-cancel');return True
  b=Backend()
  with self.assertRaisesRegex(ValueError,'no lease'):execute(plan('fanin-control-20k-100','enp23s0','enp21s0'),b,BANKS)
  self.assertEqual(b.calls,['observer-cancel'])
if __name__=='__main__':unittest.main()
