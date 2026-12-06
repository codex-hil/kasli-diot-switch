import copy,tempfile,unittest
from pathlib import Path
from kd09_configured_profiles import catalog,validate_activation
NAMES=('enp21s0','enp23s0','enp25s0');U='3b2ad12a-2cfa-383f-9534-dde44fb462c4'
class Profiles(unittest.TestCase):
 def fixture(self,d):
  p=d/'test.nmconnection';p.write_text('[connection]\nuuid='+U+'\ninterface-name=enp23s0\nautoconnect=true\n[ipv4]\nmethod=auto\n[ipv6]\nmethod=auto\n[wifi-security]\npsk=DO_NOT_ARCHIVE_SECRET\n');c=catalog([d]);h={v['path']:v['sha256'] for v in c.values()};n={x:dict(rc=0,stdout='GENERAL.CON-UUID:\n') for x in NAMES};n['enp23s0']['stdout']='GENERAL.CON-UUID:'+U+'\n';n['profiles']={U:dict(rc=0,stdout='connection.uuid:'+U+'\nconnection.interface-name:enp23s0\nconnection.autoconnect:yes\nipv4.method:auto\nipv6.method:auto\n')};return c,h,n
 def test_preconfigured_inactive_profile_eligible(self):
  with tempfile.TemporaryDirectory() as t:
   c,h,n=self.fixture(Path(t));self.assertNotIn('DO_NOT_ARCHIVE_SECRET',repr(c));self.assertEqual(len(validate_activation(c,h,h,n)['active']),1)
 def test_reject_mismatches(self):
  with tempfile.TemporaryDirectory() as t:
   c,h,n=self.fixture(Path(t))
   for fault in ('unknown','binding','cataloghash','changedbytes','runtimepolicy','method'):
    cc=copy.deepcopy(c);hh=dict(h);nn=copy.deepcopy(n)
    if fault=='unknown':cc={}
    if fault=='binding':cc[U]['interface']='enp25s0'
    if fault=='cataloghash':cc[U]['sha256']='0'*64
    if fault=='changedbytes':hh[next(iter(hh))]='0'*64
    if fault=='runtimepolicy':nn['profiles'][U]['stdout']=nn['profiles'][U]['stdout'].replace('ipv4.method:auto','ipv4.method:manual')
    if fault=='method':cc[U]['ipv4_method']='manual'
    with self.subTest(fault=fault),self.assertRaises(ValueError):validate_activation(cc,h,hh,nn)
 def test_duplicate_and_symlink(self):
  with tempfile.TemporaryDirectory() as t:
   d=Path(t);self.fixture(d);(d/'copy.nmconnection').write_bytes((d/'test.nmconnection').read_bytes())
   with self.assertRaises(ValueError):catalog([d])
   (d/'copy.nmconnection').unlink();(d/'copy.nmconnection').symlink_to(d/'test.nmconnection')
   with self.assertRaises(ValueError):catalog([d])
if __name__=='__main__':unittest.main()
