import unittest
from afxdp_fanin_live import LinkNotReady
from kd09_cycle_settling import settle
OWNERS={'enp21s0':41,'enp23s0':42,'enp25s0':43}
ENDS={n:35000000000 for n in OWNERS}
class Model:
 def __init__(self,mode):self.mode=mode;self.t=1;self.calls=0;self.events=[];self.qualified=0
 def now(self):return self.t
 def cancelled(self):return self.mode=='cancel'
 def owners(self):return dict(OWNERS,enp21s0=99) if self.mode=='owner' else OWNERS
 def save_settling(self,e):self.events=e
 def capture(self,i,budget,owners):
  self.calls+=1;self.t+=3000000000 if self.mode!='slow' else 6000000001
  if self.mode=='crc':raise ValueError('CRC invalid')
  if self.mode=='never' or self.mode=='thenready' and i<2:raise LinkNotReady('wholewindow7to0')
  return {'wholewindow':True,'stable':self.mode!='transition'}
 def qualify(self,o):
  self.qualified+=1
  if not o['stable']:raise ValueError('Transition in candidate baseline')
class Settling(unittest.TestCase):
 def test_two_failed_observations_preserved_then_stable(self):
  b=Model('thenready');self.assertTrue(settle(b,ENDS,OWNERS)['stable']);self.assertEqual(b.calls,3);self.assertEqual([e['status'] for e in b.events].count('LINK_NOT_READY'),2)
 def test_four_attempt_cap(self):
  b=Model('never')
  with self.assertRaises(ValueError):settle(b,ENDS,OWNERS)
  self.assertEqual(b.calls,4)
 def test_crc_transition_slow_fatal_without_retry(self):
  for mode in ('crc','transition','slow'):
   b=Model(mode)
   with self.subTest(mode=mode),self.assertRaises((ValueError,TimeoutError)):settle(b,ENDS,OWNERS)
   self.assertEqual(b.calls,1)
 def test_owner_cancel_or_insufficient_budget_no_capture(self):
  for mode in ('owner','cancel','budget'):
   b=Model(mode)
   if mode=='budget':b.t=15700000001
   with self.subTest(mode=mode),self.assertRaises((ValueError,RuntimeError)):settle(b,ENDS,OWNERS)
   self.assertEqual(b.calls,0)
if __name__=='__main__':unittest.main()
