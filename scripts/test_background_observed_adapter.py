import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from afxdp_fanin_observed import ObservedLiveBackend
from afxdp_fanin_live import LiveBackend
class Adapter(unittest.TestCase):
 def case(self,fault=None):
  events=[]
  class Process:
   def poll(self):return 1 if fault=='dead' else None
  class Observer:
   process=Process()
   def __init__(self,command,lease,directory):
    events.append('construct');self.command=command
    assert command[command.index('--duration')+1]=='30'
    assert command[command.index('--background-event-limit')+1]=='4096'
   def start(self):
    events.append('ready')
    if fault=='ready':raise TimeoutError('READY')
   def finish(self,a,b):
    events.append(('finish',a,b))
    if fault=='coverage':raise ValueError('coverage')
    return {'status':'PASS_HOST_OBSERVER_INTERVAL'}
   def cancel(self):events.append('cancel');return True
  with tempfile.TemporaryDirectory() as d,patch('afxdp_fanin_observed.BackgroundProcess',Observer),patch.object(LiveBackend,'start_receiver',side_effect=lambda *a:events.append('receiver') or {'owned':42}),patch.object(LiveBackend,'capture_packet',side_effect=lambda label:events.append(label) or b'raw'):
   b=ObservedLiveBackend({},'/bin/true',Path(d)/'result',0,{},uart_version=7);b.assert_lease=lambda:events.append('lease') or True
   clock=iter((10,20));b.now=lambda:next(clock)
   try:
    b.start_receiver({},{});b.capture_packet('baseline');b.capture_packet('final');b.finish_observer()
   finally:self.assertTrue(b.cancel_observer())
  return events
 def test_complete_order(self):
  e=self.case();self.assertEqual(e,['lease','construct','ready','receiver','baseline','final',('finish',10,20),'cancel'])
 def test_failure_paths(self):
  for fault,error in [('ready',TimeoutError),('dead',ValueError),('coverage',ValueError)]:
   with self.subTest(fault=fault),self.assertRaises(error):self.case(fault)
 def test_explicit_version(self):
  with self.assertRaises(ValueError):ObservedLiveBackend({},'/bin/true','unused',0,{})
if __name__=='__main__':unittest.main()
