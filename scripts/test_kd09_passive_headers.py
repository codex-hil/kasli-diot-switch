import struct,subprocess,sys,tempfile,unittest
from pathlib import Path
from kd09_passive_headers import classify
class Headers(unittest.TestCase):
 def frame(self,et,payload=b''):return bytes.fromhex('ffffffffffff00c08801f642')+struct.pack('!H',et)+payload
 def test_protocols(self):
  for et,name in ((0x806,'ARP'),(0x88cc,'LLDP'),(0x888e,'EAPOL')):self.assertEqual(classify(self.frame(et))['protocol'],name)
  ip=bytearray(44);ip[0]=0x60;ip[6]=58;ip[40]=135;self.assertEqual(classify(self.frame(0x86dd,ip))['icmpv6_type'],135)
  ip[6]=17;ip[40:44]=struct.pack('!HH',5353,5353);self.assertEqual(classify(self.frame(0x86dd,ip))['ports'],[5353,5353])
 def test_vlan_truncation(self):
  self.assertEqual(classify(self.frame(0x8100,struct.pack('!HH',42,0x806)))['vlans'],[42])
  for n in range(14):self.assertEqual(classify(bytes(n))['protocol'],'TRUNCATED_ETHERNET')
  self.assertEqual(classify(self.frame(0x8100,b'x'))['protocol'],'TRUNCATED_VLAN')
 def test_ipv4_fragment(self):
  ip=bytearray(24);ip[0]=0x45;ip[9]=17;ip[20:24]=struct.pack('!HH',67,68)
  self.assertEqual(classify(self.frame(0x800,ip))['ports'],[67,68]);ip[7]=1;self.assertNotIn('ports',classify(self.frame(0x800,ip)))
 def test_dryrun(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'result';r=subprocess.run([sys.executable,str(Path(__file__).with_name('kd09_passive_headers.py')),'--output',str(p)],capture_output=True,text=True);self.assertEqual(r.returncode,0);self.assertFalse(p.exists())
if __name__=='__main__':unittest.main()
