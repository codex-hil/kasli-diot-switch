#!/usr/bin/env python3
"""Mocked packet sockets only. No network/device access."""
import contextlib,io,json,signal,struct,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import capture_afxdp_background as m
class Lifecycle(unittest.TestCase):
 def case(self,fault=None):
  created=[];clock=[0.0]
  def tick():clock[0]+=.1;return clock[0]
  class Socket:
   def __init__(self):self.closed=False;self.used=False;self.index=len(created);created.append(self)
   def setsockopt(self,*args):pass
   def setblocking(self,*args):pass
   def bind(self,*args):
    if fault=='bind' and self.index==1:raise OSError('bind failed')
   def recvmsg(self,*args):
    if self.used:raise BlockingIOError
    self.used=True
    if fault=='read' and self.index==0:raise OSError('read failed')
    if fault=='cancel':signal.getsignal(signal.SIGTERM)(signal.SIGTERM,None)
    return b'\0'*12+b'\x08\x06'+b'\0'*28,[],m.socket.MSG_TRUNC if fault=='trunc' else 0,('nic',0,m.socket.PACKET_OUTGOING)
   def getsockopt(self,*args):
    if fault=='stats' and self.index==0:raise OSError('stats failed')
    return struct.pack('II',int(self.used)+(1 if fault=='unread' else 0),1 if fault=='drop' else 0)
   def close(self):
    self.closed=True
    if fault=='close' and self.index==0:raise OSError('close failed')
  def factory(*args):
   if fault=='open' and len(created)==1:raise OSError('open failed')
   return Socket()
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'observer.json';argv=['observe','--execute','--lock-fd','0','--duration','1','--output',str(out)]
   with patch('sys.argv',argv),patch.object(m.os,'readlink',return_value='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(m.fcntl,'flock'),patch.object(m.socket,'socket',factory),patch.object(m.select,'select',side_effect=lambda ss,*args:(ss,[],[])),patch.object(m.time,'monotonic',side_effect=tick),contextlib.redirect_stdout(io.StringIO()):
    rc=m.main()
   result=json.loads(out.read_text())
  self.assertTrue(all(s.closed for s in created));return rc,result
 def test_complete(self):
  rc,r=self.case();self.assertEqual(rc,0);self.assertEqual(r['status'],'PASS_OBSERVER_CAPTURE');self.assertTrue(r['coverage_complete']);self.assertEqual(r['counts']['enp21s0'],{'outgoing/ARP':1})
 def test_faults(self):
  for fault in ('open','bind','read','stats','close','drop','trunc','unread','cancel'):
   with self.subTest(fault=fault):
    rc,r=self.case(fault);self.assertEqual(rc,1);self.assertEqual(r['status'],'FAIL_OBSERVER_COVERAGE')
if __name__=='__main__':unittest.main(verbosity=2)
