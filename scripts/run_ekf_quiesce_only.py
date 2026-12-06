#!/usr/bin/env python3
"""Quiesce/restore diagnostic; optional explicit fixed AF_XDP trial, no FPGA programming."""
import argparse,json,os,signal,sys,time
from pathlib import Path
from run_afxdp_probe import watch
from plan_ekf_quiesce import make_plan,NICS,fields
from ekf_quiesce_io import QuiesceIO
from ekf_quiesce_transaction import run_transaction
from ekf_profile_integrity import profile_hashes
from verify_ekf_restore import compare_restore
from afxdp_load_profiles import PROFILES
from ekf_nm_profiles import collect_profiles
from ekf_baseline_admission import require_baseline,require_matching_baselines
PROFILE_DIRS=('/etc/NetworkManager/system-connections','/run/NetworkManager/system-connections')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--lock-fd',type=int);p.add_argument('--directory',type=Path,required=True);p.add_argument('--traffic-probe',type=Path,help='Explicitly opt into fixed1000frame1000pps AF_XDP trial while quiesced');p.add_argument('--traffic-profile',choices=sorted(PROFILES),default='sanity');a=p.parse_args()
 if a.traffic_profile!='sanity' and a.traffic_probe is None:p.error('Load profile requires explicit traffic probe')
 if a.traffic_probe is not None:a.traffic_probe=a.traffic_probe.resolve(strict=True)
 if not a.execute:print('Dry run: '+('fixed lowrate traffic inside quiesce transaction' if a.traffic_probe else 'quiesce/restore only')+', no hardware access');return
 io=QuiesceIO(live=True,lock_fd=a.lock_fd);a.directory.mkdir(exist_ok=False);base=Path(__file__).resolve().parent;cancel=[False]
 handlers={sig:signal.signal(sig,lambda *_:cancel.__setitem__(0,True)) for sig in (signal.SIGINT,signal.SIGTERM)}
 def tool(args,timeout=6):
  r=watch(args,a.lock_fd,timeout)
  if r['rc'] or r['timeout'] or r['interrupted']:raise RuntimeError('Tool failed: '+str(args)+': '+r['output'])
  return r['output']
 def save(name,value):(a.directory/name).write_text(json.dumps(value,indent=2)+'\n')
 def inventory(label):
  path=a.directory/(label+'-inventory.json')
  tool([sys.executable,str(base/'collect_ekf_isolation_preflight.py'),'--execute','--lock-fd','0','--output',str(path)],45)
  inv=json.loads(path.read_text())
  nm=collect_profiles(tool,lambda partial:save(label+'-nm.json',partial))
  return inv,nm

 def ready(label):
  path=a.directory/(label+'-ready.json');tool([sys.executable,str(base/'wait_panel_ready.py'),'--lock-fd','0','--output',str(path)],45)
  if json.loads(path.read_text()).get('status')!='PASS_FRESH_READY_WINDOW':raise RuntimeError('Fresh PCS missing')
 def quiet():
  ready('quiesced')
  if cancel[0]:return False
  for n in NICS:
   j=json.loads(tool(['ip','-j','address','show','dev',n]))
   if len(j)!=1 or j[0]['addr_info']:return False
  path=a.directory/'quiet-fpga.json';tool([sys.executable,str(base/'capture_panel_counters.py'),'--lock-fd','0','--duration','3','--output',str(path)],6);j=json.loads(path.read_text());packets=j.get('packets',[])
  if j.get('status')!='VALID_COUNTER_PACKETS' or len(packets)<2 or j.get('sequence_gaps')!=0 or j.get('generations_advance') is not True:return False
  if any(x['link_mask']!=7 or not x['valid'] or x['error'] for x in packets):return False
  return packets[0]['banks'][0]['counters']==packets[-1]['banks'][0]['counters'] and all(packets[0]['banks'][i]['counters']==packets[-1]['banks'][i]['counters'] for i in (1,2))
 result={}
 try:
  if Path('/proc/net/pktgen').exists():raise RuntimeError('Existing pktgen left untouched')
  initial,inm=inventory('initial');require_baseline(initial,inm)
  if cancel[0]:raise RuntimeError('Cancelled before second baseline')
  before,bnm=inventory('before');save('baseline-admission.json',require_matching_baselines(initial,inm,before,bnm))
  plan=make_plan(before,bnm);save('plan.json',plan)
  required={p['uuid'] for p in plan['profile_restoration']};profiles=profile_hashes(PROFILE_DIRS,required);save('profiles-before.json',profiles)
  if cancel[0]:raise RuntimeError('Cancelled before mutations')
  def restored():
   # Restoration ignores cancellation but remains bounded. Independent evidence
   # is always collected; failures are not repaired by changing unknown profiles.
   errors=[]
   try:ready('restored')
   except Exception as exc:errors.append('PCS: '+str(exc))
   try:
    after,anm=inventory('after');report=compare_restore(before,after,bnm,anm);save('restore-comparison.json',report)
    if report['status']!='PASS_OBSERVED_RESTORE_STATE':errors.extend(report['errors'])
   except Exception as exc:errors.append('Inventory: '+str(exc))
   try:
    final=profile_hashes(PROFILE_DIRS,required);save('profiles-after.json',final)
    if final!=profiles:errors.append('Profile bytes/set changed')
   except Exception as exc:errors.append('Profiles: '+str(exc))
   save('restoration-errors.json',errors)
   return not errors
  def test():
   if a.traffic_probe is None:return {'pass':True,'scope':'Quiet quiesce-only diagnostic; no traffic'}
   from ekf_quiesced_traffic import traffic_result
   return traffic_result(watch,base,a.traffic_probe,a.directory/'traffic',a.lock_fd,lambda:cancel[0],profile=a.traffic_profile)
  result=run_transaction(plan,a.directory/'journal.json',io.execute,lambda action:io.execute(action,undo=True),quiet,test,restored,stop=lambda:cancel[0])
 except Exception as exc:result=dict(status='FAIL_PREFLIGHT_OR_CONTROLLER',error=str(exc))
 finally:
  save('summary.json',result)
  for sig,handler in handlers.items():signal.signal(sig,handler)
 print(json.dumps(result));return 0 if result.get('status')=='PASS_CALLBACK_TRANSACTION_RESTORED' else 1
if __name__=='__main__':raise SystemExit(main())
