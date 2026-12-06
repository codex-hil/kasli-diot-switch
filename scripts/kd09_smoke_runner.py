import fcntl,hashlib,json,os,signal,subprocess,time
from pathlib import Path
r=Path(__file__).resolve().parent;os.chdir(r)
assert os.geteuid()==0
assert os.readlink('/proc/self/fd/0')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
fcntl.flock(0,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert Path('/etc/hostname').read_text().strip()=='CODEX-HIL-STATION1'
assert Path('/sys/bus/usb/devices/1-1/idVendor').read_text().strip()=='0403'
assert Path('/sys/bus/usb/devices/1-1/idProduct').read_text().strip()=='6011'
for n,mac in [('enp21s0','00:c0:88:01:f6:40'),('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')]:
 assert Path('/sys/class/net',n,'address').read_text().strip()==mac
assert not Path('/proc/net/pktgen').exists(),'Existing pktgen left untouched'
for nic in ('enp21s0','enp23s0','enp25s0'):
 info=json.loads(subprocess.check_output(['ip','-j','-d','link','show','dev',nic],text=True))[0]
 assert not info.get('xdp'),'Existing XDP attachment left untouched'
for line in (r/'hashes.txt').read_text().splitlines():
 digest,name=line.split();assert hashlib.sha256((r/name).read_bytes()).hexdigest()==digest
out=r/'results';out.mkdir(exist_ok=False)
active=[]
def run(name,args,seconds):
 with (out/(name+'.log')).open('w') as log:
  p=subprocess.Popen(args,stdin=0,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);active.append(p)
  try:return p.wait(timeout=seconds)
  finally:
   if p.poll() is None:
    os.killpg(p.pid,signal.SIGTERM)
    try:p.wait(timeout=3)
    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
   active.remove(p)
def interrupted(n,frame):raise SystemExit(128+n)
signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
def ready(name,version):
 return run(name,['python3','wait_panel_ready.py','--lock-fd','0','--output',str(out/(name+'.json')),'--version',str(version)],45)==0
def load(name,bit):
 return run(name,['openocd','-f','ekf_panel_jtag.cfg','-c',f'init; pld load 0 {bit}; shutdown'],max(90,int((r/bit).stat().st_size*16/1000000)+20))==0
s=dict(ingress_kbytes=4,fallback_ingress_kbytes=4,status='FAIL',scope='KD09 finite24-case frame smoke and coherent RX/TX lifetime telemetry; no sustained or fan-in qualification',candidate_sha256=hashlib.sha256((r/'candidate.bit').read_bytes()).hexdigest(),golden_sha256=hashlib.sha256((r/'golden.bit').read_bytes()).hexdigest(),changed=False,retained='PREVIOUS_RUNTIME',restored=False)
passed=False
candidate_attempted=False;baseline_loaded=False
try:
 assert run('jtag-identity',['openocd','-f','ekf_panel_jtag.cfg','-c','init; scan_chain; shutdown'],20)==0
 assert '0x13636093' in (out/'jtag-identity.log').read_text().lower(),'Wrong JTAG identity'
 s['previous_runtime_ready']=ready('before-ready',8)
 assert s['previous_runtime_ready'],'Previous qualified KD08 4KiB runtime not ready; no candidate load or SFP change'
 s['changed']=True;candidate_attempted=True
 assert load('program-candidate','candidate.bit'),'Candidate programming failed'
 assert ready('candidate-ready',9),'Candidate PCS not ready'
 rc=run('frames',['python3','panel_frame_test.py','enp21s0','enp23s0','enp25s0','--execute','--lock-fd','0','--output',str(out/'frames.json')],20)
 assert rc==0 and json.loads((out/'frames.json').read_text())['status']=='PASS_FINITE_FRAME_FORWARDING','Frame regression failed'
 assert ready('final-ready',9),'Final PCS not ready'
 first=json.loads((out/'candidate-ready.json').read_text())['windows'][-1]['capture']
 last=json.loads((out/'final-ready.json').read_text())['windows'][-1]['capture']
 a=json.loads(Path(first).read_text())['packets'][-1];b=json.loads(Path(last).read_text())['packets'][-1]
 s['counter_deltas']=[]
 s['tx_overflow_before']=a['tx_overflow'];s['tx_overflow_after']=b['tx_overflow']
 assert a['tx_overflow']==b['tx_overflow']==[0,0,0,0], 'Unexpected physical/CPU TX overflow in smoke'
 assert 0<((b['tx_generation']-a['tx_generation'])&0xffffffff)<2**31, 'Stale TX generation'

 for packet in (a,b):
  assert packet['version']==9 and packet['tx_first_fault_raw']==[0]*4
  assert all(row==dict(data_only=0,metadata_only=0,both=0) for row in packet['tx_reject_counters'])
  assert all(bank['first_fault_raw']==0 and bank['first_fault'] is None for bank in packet['banks']),'Unexpected first fault during finite smoke'
 for x,y in zip(a['banks'],b['banks']):
  delta={k:y['counters'][k]-v for k,v in x['counters'].items()}
  assert all(v>=0 for v in delta.values()),'Counter reset during smoke'
  assert all(v==0 for k,v in delta.items() if k!='checked_eof'),('Smoke error/drop',delta)
  s['counter_deltas'].append(delta)
 s['progress_deltas']=[]
 for x,y in zip(a['tx_progress'],b['tx_progress']):
  assert 0<((y['generation']-x['generation'])&0xffffffff)<2**31,'Stale progress generation'
  delta={k:y['counters'][k]-v for k,v in x['counters'].items()}
  assert all(v>=0 for v in delta.values()) and delta['sampled_cycles']>0 and delta['accepted_byte_cycles']>0,'Progress reset/stale/no egress'
  assert all(delta[k]==0 for k in ('link_down_edges','reset_rise_edges','inactive_cycles')),'Link/restart/inactive during smoke'
  s['progress_deltas'].append(delta)
 from kd09_smoke_checks import assess
 s['rx_spacing_smoke']=assess(json.loads(Path(first).read_text()),json.loads(Path(last).read_text()))
 passed=True;s.update(status='PASS_FINITE_FRAME_FORWARDING',retained='KD09_4K_TRACE_P0_RX_SPACING_DIAGNOSTIC')
except BaseException as e:s['error']=repr(e)
finally:
 if s['changed'] and not passed and candidate_attempted:
  try:
   s['restored']=load('restore-golden','golden.bit') and ready('restore-ready',8)
   s['retained']='PREVIOUS_GOLDEN' if s['restored'] else 'RESTORATION_FAILED_UNKNOWN'
  except BaseException as e:s['restoration_error']=repr(e);s['retained']='RESTORATION_FAILED_UNKNOWN'
 if not passed and baseline_loaded and not candidate_attempted:s['retained']='KNOWN_GOLDEN_PROGRAMMED_UART_OR_PCS_NOT_READY'
 (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(s),flush=True)
raise SystemExit(0 if passed else 3 if s['retained']=='RESTORATION_FAILED_UNKNOWN' else 1)
