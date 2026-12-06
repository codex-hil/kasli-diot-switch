"""Leased finite KD09 source proofs and one combined pressure/recovery trial; no FPGA writes. Requires prior qualified KD09 smoke."""
import fcntl,hashlib,json,os,signal,subprocess,sys
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute',action='store_true');args=parser.parse_args()
if not args.execute:
 print('Dry run: one combined pressure/pre-ACK recovery trial; no device access');raise SystemExit(0)
root=Path(__file__).resolve().parent;os.chdir(root);os.environ['LD_LIBRARY_PATH']=str(root/'lib')
assert os.geteuid()==0 and os.readlink('/proc/self/fd/0')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
fcntl.flock(0,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert Path('/etc/hostname').read_text().strip()=='CODEX-HIL-STATION1'
for line in (root/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(root/'scripts'))
from afxdp_trial_checks import nic_stats
from run_afxdp_probe import empty
from afxdp_background_review import generator_check
from afxdp_fanin_live import source_proof,BANKS
from kd09_attached_recovery_backend import AttachedRecoveryBackend as LiveBackend
from afxdp_fanin_contract import plan
from afxdp_fanin_executor import execute,CleanupUnknown
out=root/'results';out.mkdir(exist_ok=False);(out/'hashes.txt').write_bytes((root/'hashes.txt').read_bytes())
active=[]
def cancel(n,frame):raise SystemExit(128+n)
signal.signal(signal.SIGTERM,cancel);signal.signal(signal.SIGINT,cancel)
def run(name,cmd,timeout):
 with (out/(name+'.log')).open('w') as log:
  p=subprocess.Popen(cmd,stdin=0,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);active.append(p)
  try:return p.wait(timeout=timeout)
  finally:
   if p.poll() is None:
    os.killpg(p.pid,signal.SIGTERM)
    try:p.wait(timeout=15)
    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
   active.remove(p)
s=dict(status='FAIL',programmed=False,scope='Finite2x100 fan-in observation, not sustained/wire-rate signoff',steps=[]);clean=True;unknown=False
try:
 for name in ('fanin-overload-100',):plan(name,'enp23s0','enp21s0')
 assert Path('/sys/bus/usb/devices/1-1/idVendor').read_text().strip()=='0403'
 assert Path('/sys/bus/usb/devices/1-1/idProduct').read_text().strip()=='6011'
 assert not Path('/proc/net/pktgen').exists()
 for n,mac in [('enp21s0','00:c0:88:01:f6:40'),('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')]:
  assert Path('/sys/class/net',n,'address').read_text().strip()==mac
  assert run('initial-inspect-'+n,[str(root/'afxdp_rx_probe'),'--inspect',n],5)==0
  assert empty(json.loads((out/('initial-inspect-'+n+'.log')).read_text()))
 assert run('initial-ready',['python3','scripts/wait_panel_ready.py','--lock-fd','0','--version','9','--output',str(out/'initial-ready.json')],45)==0
 queues={};proofs={}
 for i,src in enumerate(('enp23s0','enp25s0')):
  dst='enp21s0';label='rss-'+src
  assert run(label+'-before',['ethtool','-S',dst],5)==0
  a=nic_stats((out/(label+'-before.log')).read_text())
  assert run(label,['python3','scripts/panel_pktgen_calibrate.py','--execute','--mode','single','--src',src,'--dst',dst,'--count','1000','--size','60','--pps','1000','--lock-fd','0','--output',str(out/(label+'.json'))],15)==0
  generator_check(json.loads((out/(label+'.json')).read_text()),src,dst,1000,60,1000)
  assert run(label+'-after',['ethtool','-S',dst],5)==0
  b=nic_stats((out/(label+'-after.log')).read_text());delta={q:b[f'rx_queue_{q}_packets']-a[f'rx_queue_{q}_packets'] for q in range(4)}
  candidates=[q for q,v in delta.items() if v>=1000]
  assert len(candidates)==1 and all(v>=0 for v in delta.values()) and candidates[0] in (1,2),(src,delta)
  queues[src]=candidates[0];s['steps'].append(dict(source=src,queue_delta=delta,queue=queues[src]));proofs[src]=out/('proof-'+src)
  print('START_PROOF '+src,flush=True)
  cmd=['python3','scripts/run_afxdp_single.py','--fpga-version','9','--execute','--stable-snapshots','--background-review','--queue',str(queues[src]),'--source-fpga-bank',str(BANKS[src]),'--src',src,'--dst',dst,'--count','1000','--size','60','--pps','1000','--probe',str(root/'afxdp_rx_probe'),'--directory',str(proofs[src]),'--lock-fd','0']
  rc=run('proof-'+src,cmd,90);assert rc==0,(src,rc)
  assert source_proof(proofs[src],src,dst,9)==queues[src]
  print('PASS_PROOF '+src,flush=True)
 assert len(set(queues.values()))==1,'Flows on different queues; no RSS tuning or two-source launch'
 for repetition,(label,profile) in enumerate((('overload','fanin-overload-100'),),1):
  print('START_FANIN '+profile,flush=True);p=plan(profile,'enp23s0','enp21s0')
  backend=LiveBackend(p,root/'afxdp_rx_two_source',out/label,0,proofs,uart_version=9)
  result=execute(p,backend,{src:BANKS[src] for src in proofs})
  (out/label/'summary.json').write_text(json.dumps(result,indent=2)+'\n');s['steps'].append(dict(profile=profile,repetition=repetition,result=result));print('PASS_FANIN '+profile,flush=True)
 history=json.loads((out/'overload/history-assembled.json').read_text())
 assert history['port']==0 and history['rows'][-1]['event']&4,'Complete first-reject history required'
 observation=json.loads((out/'overload/history-observation.json').read_text())
 assert observation['status']=='COMPLETE_FROZEN_HISTORY_CAPTURED'
 s['history_observation']=observation;s['history_rows']=len(history['rows']);s['first_reject']=history['rows'][-1]
 s['rx_spacing_observation']=json.loads((out/'overload/rx-spacing-observation.json').read_text())
 recovery=json.loads((out/'overload/attached-recovery.json').read_text())
 assert recovery['status']=='PASS_TWO_FRAME_ATTACHED_RECOVERY_BEFORE_ACK' and recovery['interval']['status']=='PASS_ATTACHED_RECOVERY_COUNTER_INTERVAL'
 assert recovery['calibration']['owned']==recovery['probe']['owned'] and recovery['finished_ns']<=recovery['admission']['latest_phase_finish_ns']
 s['attached_recovery']=recovery
 s['status']='PASS_FINITE_KD09_PRESSURE_AND_ATTACHED_RECOVERY'

except CleanupUnknown as e:unknown=True;s['error']=repr(e)
except BaseException as e:s['error']=repr(e)
finally:
 s['final_xdp']={}
 for n in ('enp21s0','enp23s0','enp25s0'):
  try:
   rc=run('final-inspect-'+n,[str(root/'afxdp_rx_probe'),'--inspect',n],5);x=json.loads((out/('final-inspect-'+n+'.log')).read_text());s['final_xdp'][n]=x;clean=clean and rc==0 and empty(x)
  except BaseException as e:clean=False;s['final_xdp'][n]=repr(e)
 s['pktgen_absent']=not Path('/proc/net/pktgen').exists();clean=clean and s['pktgen_absent']
 try:s['pcs_ready']=run('final-ready',['python3','scripts/wait_panel_ready.py','--lock-fd','0','--version','9','--output',str(out/'final-ready.json')],45)==0
 except BaseException as e:s['pcs_ready']=False;s['pcs_error']=repr(e)
 clean=clean and s['pcs_ready'] and not unknown
 if not clean:s['status']='CLEANUP_UNKNOWN_RETAIN_LEASES'
 (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(s),flush=True)
raise SystemExit(0 if s['status'].startswith('PASS_') else 3 if not clean else 1)
