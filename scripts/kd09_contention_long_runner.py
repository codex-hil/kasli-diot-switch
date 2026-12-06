"""Leased ONE KD09 contention2x800k10s trial/configurationrestore; no FPGA writes. Requires prior qualified KD09 smoke."""
import fcntl,hashlib,json,os,signal,subprocess,sys
from pathlib import Path
import argparse
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute',action='store_true');args=parser.parse_args()
if not args.execute:
 print('Dry run: ONE contention2x800k10s trial/configurationrestore; no device access');raise SystemExit(0)
if sys.flags.optimize:raise RuntimeError('Optimized Python forbidden for leased runner guards')
root=Path(__file__).resolve().parent;os.chdir(root);os.environ['LD_LIBRARY_PATH']=str(root/'lib')
assert os.geteuid()==0 and os.readlink('/proc/self/fd/0')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
fcntl.flock(0,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert Path('/etc/hostname').read_text().strip()=='CODEX-HIL-STATION1'
seen=set()
for line in (root/'hashes.txt').read_text().splitlines():
 h,n=line.split();f=Path(n)
 if f.is_absolute() or '..' in f.parts or n in seen or (root/f).is_symlink():raise ValueError('Invalid frozen file path')
 seen.add(n)
 if hashlib.sha256((root/f).read_bytes()).hexdigest()!=h:raise ValueError('Frozen file hash mismatch')
if not {'run.py','afxdp_rx_probe','afxdp_rx_contention_long'}<=seen:raise ValueError('Required frozen files missing')
sys.path.insert(0,str(root/'scripts'))
from run_afxdp_probe import empty
from kd09_profiled_live import ProfiledCollector
from kd09_quiet_observer import QuietObserver
from kd09_contention_long_transaction import execute
from kd09_contention_long_stage import ContentionStage
from afxdp_fanin_executor import CleanupUnknown
out=root/'results';out.mkdir(exist_ok=False);(out/'hashes.txt').write_bytes((root/'hashes.txt').read_bytes())
active=[]
cancelled={'requested':False}
def cancel(n,frame):cancelled['requested']=True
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
s=dict(status='FAIL',evidence_origin='physical',programmed=False,scope='ONE contention2x800k10strial with2000cal+2000sourceproof; configuration-onlyrestore, no fullswitchsignoff',steps=[]);clean=True;unknown=False
try:
 assert Path('/sys/bus/usb/devices/1-1/idVendor').read_text().strip()=='0403'
 assert Path('/sys/bus/usb/devices/1-1/idProduct').read_text().strip()=='6011'
 assert not Path('/proc/net/pktgen').exists()
 for n,mac in [('enp21s0','00:c0:88:01:f6:40'),('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')]:
  assert Path('/sys/class/net',n,'address').read_text().strip()==mac
  assert run('initial-inspect-'+n,[str(root/'afxdp_rx_probe'),'--inspect',n],5)==0
  assert empty(json.loads((out/('initial-inspect-'+n+'.log')).read_text()))
 assert run('initial-ready',['python3','scripts/wait_panel_ready.py','--lock-fd','0','--version','9','--output',str(out/'initial-ready.json')],45)==0
 print('START_V2_QUIESCE_BEFORE_CLOSED_80K_TRIAL',flush=True)
 collector=ProfiledCollector(out/'transaction',0)
 quiet=QuietObserver(collector);backend=collector.adapter(quiet.quiet,quiet.observe)
 backend.stop=lambda:cancelled['requested']
 stage=ContentionStage(collector,root,root/'first-stage',cancelled=lambda:cancelled['requested'])
 def run_trial():
  backend._management_guard();return stage.run()
 backend.run_contention_trial=run_trial
 result=execute(backend,collector.directory/'journal.json')
 s['transaction']=result
 unknown=result['retain_leases']
 if result['status']=='PASS_CONTENTION_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED':s['status']='PASS_KD09_CONTENTION_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED'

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
