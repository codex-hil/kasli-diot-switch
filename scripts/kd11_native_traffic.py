"""Two-stage native acquisition; first known rate then finite10x offered load."""
import json,os,signal,socket,subprocess,time
from pathlib import Path
from kd11_physical_runner import NICS,CONTROL_MAC,decode_nic_reply
from kd11_protocol import command,control_frame
from kd11_lane_time import require_capture_tail
CASES=[dict(run=4100,count=256,period=1000000,expected=5376),dict(run=4101,count=4096,period=100000,expected=86016)]
STATUS='PASS_NATIVE2_KNOWN_THEN_HIGHER_LOAD_91392_NIC_DATA_46_REPLIES'
CHILD_CLEANUP_UNKNOWN=False

def stop_child(child):
 global CHILD_CLEANUP_UNKNOWN
 if child.poll() is not None:return
 try:
  os.killpg(child.pid,signal.SIGTERM)
  try:child.wait(timeout=2)
  except subprocess.TimeoutExpired:
   os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=2)
 except BaseException:
  CHILD_CLEANUP_UNKNOWN=True;raise RuntimeError('Native child cleanup unknown; retain leases')

def assess_native(case,stats,account,final,generators,busy,launch_ns,ready):
 count=case['count'];sources=list(range(7));expected=case['expected']
 if stats.get('status')!='PASS_BOUNDED_NATIVE_CAPTURE' or stats.get('records')!=expected or stats.get('capped') is not False or stats.get('cancelled') is not False:raise ValueError('Native acquisition incomplete')
 if ready.get('status')!='NATIVE_SOCKETS_READY' or ready['started_ns']!=stats['started_ns'] or ready['end_ns']!=stats['started_ns']+6000000000 or stats['finished_ns']<ready['end_ns']:raise ValueError('Native ready/deadline proof')
 ports=stats.get('ports',[])
 if [p['nic'] for p in ports]!=list(NICS) or any(p['received']!=7*count or p['kernel_packets']!=7*count or p['kernel_drops']!=0 or p['socket_rcvbuf']<8*1024*1024 for p in ports):raise ValueError('Native NIC/kernel count/drop/buffer mismatch')
 if account.get('status')!='PASS_EXACT_STREAM' or account.get('records')!=expected or any(account[k] for k in ('missing','invalid','duplicates','reordered','unexpected','truncated')) or account['unique']!=[[count]*7+[0]]*3:raise ValueError('Native exact byte/sequence accounting')
 if not 0<=launch_ns<=250000000 or set(busy)!=set(sources) or any(not busy[i]['generator_busy'] or busy[i]['sent']>=count or busy[i]['generator_rejected'] for i in sources):raise ValueError('Simultaneous unfinished-generator proof')
 if not final['analyzer_complete'] or final['analyzer_armed'] or final['analyzer_busy'] or final['run']!=case['run']:raise ValueError('Analyzer completion/run')
 if final['counters']['total']!=7*count or final['counters']['good']!=7*count or any(v for k,v in final['counters'].items() if k not in ('total','good')):raise ValueError('Analyzer totals/error/foreign')
 if final['source_good']!=[count]*7+[0]*4 or final['source_last']!=[count]*7+[0]*4:raise ValueError('Analyzer source conservation')
 if set(generators)!=set(sources) or any(g['sent']!=count or g['generator_rejected'] or g['commands_rejected'] or g['generator_busy'] for g in generators.values()):raise ValueError('Generator sent/reject/idle')
 return True

def traffic_trial(output):
 root=Path(__file__).resolve().parent;host=bytes.fromhex(NICS['enp21s0'].replace(':',''));tid=0;records=[]
 # Control-only sockets prevent Python from processing the high-rate data stream.
 with socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(0x88b6)) as control:
  control.bind(('enp21s0',0x88b6));control.settimeout(.05)
  for index,case in enumerate(CASES):
   replies=[];events=[];native_dir=output/f'native-{index}';native_dir.mkdir(exist_ok=False)
   paths={k:native_dir/n for k,n in [('data','capture.bin'),('stats','stats.json'),('ready','ready.json')]}
   log=(native_dir/'child.log').open('wb');child=None
   def exchange(lane,cmd,phase):
    nonlocal tid
    tid+=1;raw=control_frame(lane,tid,cmd,host=host)[8:-4];control.send(raw);end=time.monotonic()+2
    while time.monotonic()<end:
     try:reply,address=control.recvfrom(4096)
     except socket.timeout:continue
     events.append(dict(packet_type=address[2],raw=reply.hex(),monotonic_ns=time.monotonic_ns()))
     if len(events)>128:raise ValueError('Bounded control event limit')
     if address[2]==socket.PACKET_OUTGOING:
      if reply!=raw:raise ValueError('Unexpected outgoing control')
      continue
     decoded=decode_nic_reply(reply,tid,lane,host)
     replies.append(dict(phase=phase,target=lane,tid=tid,raw=reply.hex(),monotonic_ns=time.monotonic_ns()))
     return decoded
    raise ValueError('Missing control-only reply')
   try:
    child=subprocess.Popen([str(root/'kd11_rx_capture'),'--execute','--guarded-local-leases','6',str(case['expected']+1024),str(paths['data']),str(paths['stats']),str(paths['ready'])],stdin=0,stdout=log,stderr=log,start_new_session=True)
    end=time.monotonic()+1;ready=None
    while time.monotonic()<end:
     if child.poll() is not None:raise ValueError('Native receiver exited before readiness')
     try:ready=json.loads(paths['ready'].read_text())
     except (OSError,ValueError):time.sleep(.005);continue
     break
    if ready is None or ready.get('status')!='NATIVE_SOCKETS_READY':raise ValueError('Native sockets did not become ready')
    if time.monotonic_ns()-ready['started_ns']>250000000:raise ValueError('Native launch readiness stale')
    exchange(7,command('arm',run=case['run'],count=case['count'],size=1514,destination=(1<<48)-1,sources=127),'arm')
    begin=time.monotonic_ns()
    for lane in range(7):
     require_capture_tail(case['count'],case['period'],lane,time.monotonic_ns(),ready['end_ns'])
     start=exchange(lane,command('start',run=case['run'],count=case['count'],period=case['period'],size=1514,destination=(1<<48)-1),'start')
     if not start['generator_busy'] or start['generator_rejected']:raise ValueError('Start busy/admission proof')
    launch_ns=time.monotonic_ns()-begin
    if launch_ns>250000000:raise ValueError('Launch span exceeded overlap budget')
    busy={lane:exchange(lane,command('disarm'),'busy-proof') for lane in range(7)}
    if any(not v['generator_busy'] or v['sent']>=case['count'] for v in busy.values()):raise ValueError('Unfinished concurrent generator proof')
    if child.wait(timeout=8)!=0:raise ValueError('Native capture failed; see retained stats/log')
    final=exchange(7,command('disarm'),'final')
    generators={lane:exchange(lane,command('stop'),'sent-proof') for lane in range(7)}
    stats=json.loads(paths['stats'].read_text())
    with paths['data'].open('rb') as data:
     checked=subprocess.run([str(root/'kd11_rx_account'),str(case['run']),'1514',str(case['count']),'127'],stdin=data,capture_output=True,timeout=15)
    (native_dir/'account.stdout').write_bytes(checked.stdout);(native_dir/'account.stderr').write_bytes(checked.stderr)
    account=json.loads(checked.stdout)
    record=dict(case=case,ready=ready,launch_span_ns=launch_ns,busy_snapshots=busy,snapshot=final,generator_snapshots=generators,native_stats=stats,native_account=account,replies=replies)
    (output/f'native-case-{index}.json').write_text(json.dumps(record,indent=2)+'\n')
    if checked.returncode or checked.stderr:raise ValueError('Native accounting process refused stream')
    assess_native(case,stats,account,final,generators,busy,launch_ns,ready);records.append(record)
   finally:
    (native_dir/'control-events.json').write_text(json.dumps(events,indent=2)+'\n')
    if child is not None:stop_child(child)
    log.close()
 return dict(status=STATUS,cases=2,data_frames=91392,replies=46,first_case_validation_passed=True,high_case_native_packets=86016,high_case_sources=7,high_case_count_per_source=4096,high_case_period_cycles=100000,scope='Finite10x offered-rate increase after known-rate native acquisition proof; exactNIC/source/FPGA/kernel counts, not line-rate/soak/latency proof')
