import tempfile,unittest
from pathlib import Path
from check_resources import check,FULL_DEVICE_LIMITS
class ResourcePolicy(unittest.TestCase):
 def report(self,p,excess=False):
  p.write_text('Device : xc7a200tffg1156-3\n'+'\n'.join('| '+n+' | '+str((v+1) if excess else v)+' |' for n,v in FULL_DEVICE_LIMITS.items()))
 def test_explicit_full_device_and_default_unchanged(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'rpt';self.report(p)
   self.assertTrue(check(p,True)['resource_limits_met']);self.assertFalse(check(p)['resource_limits_met'])
 def test_physical_capacity_still_enforced(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'rpt';self.report(p,True);self.assertFalse(check(p,True)['resource_limits_met'])
if __name__=='__main__':unittest.main()
