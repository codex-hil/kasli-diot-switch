"""Mock sockets/select/clock; no physical hardware or socket creation."""
import json,struct,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import kd09_passive_headers as m
class Sock:
 def __init__(self,fail=False):self.closed=False;self.fail=fail
 def bind(self,a):
  self.name=a[0]
  if self.fail:raise OSError('bind fail')
 def setblocking(self,v):assert v is False
 def recvfrom(self,n):return bytes.fromhex('ffffffffffff00c08801f6420806'),(self.name,0,4,0,b'')
 def getsockopt(self,*a):return struct.pack('II',5,1)
 def getsockname(self):return (self.name,)
 def close(self):self.closed=True
class Sel:
 def __init__(self):self.keys=[];self.closed=False
 def register(self,s,e,n):self.keys.append(SimpleNamespace(fileobj=s,data=n))
 def select(self,t):return [(k,1) for k in self.keys]
 def close(self):self.closed=True
class Lifecycle(unittest.TestCase):
 def run_case(self,fault=None):
  sockets=[];sel=Sel();clock=[0]
  def factory(*a):s=Sock(fault=='bind' and len(sockets)==1);sockets.append(s);return s
  def now():clock[0]+=1_000_000_000 if fault=='deadline' else 1000;return clock[0]
  original=Path.read_text
  def read(p,*a,**kw):
   if str(p).startswith('/sys/class/net/'):return m.NICS[p.parts[-2]][0]
   return original(p,*a,**kw)
  with tempfile.TemporaryDirectory() as t:
   out=Path(t)/'capture.json'
   with patch.object(sys,'argv',['observer','--execute','--output',str(out)]),patch.object(m.os,'geteuid',return_value=0),patch.object(m.socket,'gethostname',return_value='CODEX-HIL-STATION1'),patch.object(m.os,'readlink',return_value='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(m.fcntl,'flock'),patch.object(Path,'read_text',read),patch.object(m.socket,'socket',factory),patch.object(m.selectors,'DefaultSelector',return_value=sel),patch.object(m.time,'monotonic_ns',now):
    if fault=='bind':
     with self.assertRaises(OSError):m.main()
    else:m.main()
   r=json.loads(out.read_text());self.assertTrue(all(s.closed for s in sockets));self.assertTrue(sel.closed)
   return r
 def test_cap(self):
  r=self.run_case();self.assertEqual(len(r['rows']),256);self.assertTrue(r['capped']);self.assertTrue(all(v['drops']==1 for v in r['socket_statistics'].values()))
 def test_deadline(self):self.assertLess(len(self.run_case('deadline')['rows']),256)
 def test_partial_setup_cleanup(self):self.assertEqual(self.run_case('bind')['status'],'FAILED')
if __name__=='__main__':unittest.main()
