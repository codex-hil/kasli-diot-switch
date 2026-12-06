"""Full adapter/allowlist/journal/quiet raw UART with fake device commands."""
import copy,json,tempfile,unittest
from pathlib import Path
from kd09_profiled_observation import ProfiledAdapter
from kd09_fixture_transaction_v2 import execute
from kd09_quiet_observer import QuietObserver
from kd09_test_model import capture
from plan_ekf_quiesce import NICS,fields
ROOT=Path(__file__).resolve().parents[1]
class Coupled(unittest.TestCase):
 def case(self,fault=None):
  obs=json.loads((ROOT/'evidence/kd09-stability-hardware-v1-2026-10-27/results/observation/stability-0.json').read_text());inv=obs['inventory'];nm=obs['nm'];state=copy.deepcopy(inv);current=copy.deepcopy(nm);now=[1];writes=[];undercapture=[0]
  def run(cmd):
   if cmd[:4]==['ip','-j','route','get']:return json.dumps([dict(dst='192.168.2.107',dev='mgmt0',prefsrc='192.168.2.12')])
   if cmd[:7]==['ip','-j','-d','link','show','dev','mgmt0']:return json.dumps([dict(ifname='mgmt0',address='00:11:22:33:44:55',parentdev='0000:01:00.0',link_type='ether',operstate='UP')])
   if cmd[:3]==['ip','-j','address']:return state['ports'][cmd[-1]]['commands']['addresses']['stdout']
   if cmd[:3]==['ip','-j','-d']:return state['ports'][cmd[-1]]['commands']['link']['stdout']
   if cmd[:2]==['nmcli','-g']:return fields(current[cmd[-1]]['stdout'])[cmd[2]]
   if cmd[:2]==['sysctl','-n']:return state['ports'][cmd[-1].split('.')[3]]['ipv6']['disable_ipv6']
   writes.append(cmd)
   if cmd[0]=='nmcli':
    n=cmd[5];f=fields(current[n]['stdout']);f['GENERAL.AUTOCONNECT' if cmd[6]=='autoconnect' else 'GENERAL.NM-MANAGED']=cmd[7];current[n]['stdout']='\n'.join(k+':'+v for k,v in f.items())+'\n'
   elif cmd[:2]==['sysctl','-w']:
    key,v=cmd[-1].split('=');n=key.split('.')[3];state['ports'][n]['ipv6']['disable_ipv6']=v
    if v=='1':
     addresses=json.loads(state['ports'][n]['commands']['addresses']['stdout']);addresses[0]['addr_info']=[];state['ports'][n]['commands']['addresses']['stdout']=json.dumps(addresses)
    else:state['ports'][n]['commands']['addresses']=copy.deepcopy(inv['ports'][n]['commands']['addresses'])
   elif cmd[:4]!=['ip','link','set','dev']:raise AssertionError(cmd)
   if type(fault) is int and len(writes)==fault+1:raise TimeoutError('ambiguous applied command')
   return ''
  with tempfile.TemporaryDirectory() as tmp:
   d=Path(tmp)
   class Collector:
    directory=d;base=Path('offline');lease=0
    def bounded(self,cmd,lease,timeout):
     undercapture[0]+=1;out=Path(cmd[-1])
     if 'capture_panel_counters.py' in str(cmd[1]):out.write_text(json.dumps(capture(undercapture[0]*2,undercapture[0]*2,1 if fault=='fpga' and undercapture[0]>1 else 0)))
     else:out.write_text(json.dumps(dict(status='PASS_BOUNDED_PASSIVE_OBSERVATION',started_ns=0,ended_ns=20_000_000_000,capped=False,rows=[{}] if fault=='observer' else [],socket_statistics={n:dict(packets=0,drops=0) for n in NICS})))
     return dict(rc=0,timeout=False,interrupted=False)
   c=Collector();c.run=run;q=QuietObserver(c)
   def pause(s):now[0]+=round(s*1e9)
   from ekf_nm_profiles import profile_records
   catalog={u:dict(path='/offline/'+u,sha256='a'*64,interface=f['connection.interface-name'],mac='',ipv4_method='auto',ipv6_method='auto',autoconnect='yes') for u,f in profile_records(nm).items()}
   hashes={c['path']:c['sha256'] for c in catalog.values()}
   b=ProfiledAdapter(configured_profiles=lambda:catalog,run=run,inventory=lambda _:(copy.deepcopy(state),copy.deepcopy(current)),profiles=lambda:hashes,quiet_check=q.quiet,observer=q.observe,directory=d,clock=lambda:now[0],pause=pause)
   result=execute(b,d/'journal.json')
   self.assertEqual(state,inv);self.assertEqual(current,nm)
   return result,writes
 def test_success(self):
  r,w=self.case();self.assertEqual(r['status'],'PASS_FIXTURE_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED');self.assertEqual(len(w),24)
 def test_every_timeout_rolled_back(self):
  for i in range(12):
   with self.subTest(index=i):r,w=self.case(i);self.assertEqual(r['status'],'FAIL_TEST_RESTORED');self.assertFalse(r['retain_leases']);self.assertEqual(len(w),2*(i+1))
 def test_observer_failures_restore(self):
  for f in ('observer','fpga'):
   with self.subTest(fault=f):r,_=self.case(f);self.assertEqual(r['status'],'FAIL_TEST_RESTORED')
if __name__=='__main__':unittest.main()
