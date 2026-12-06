"""Eight bounded rotating-analyzer windows with configured whole-flood clock budgets.
One SRAM image throughout; finite windows, not line-rate/24h qualification.
"""
import json,os,signal,socket,subprocess,time
from pathlib import Path
from kd11_physical_runner import NICS,CONTROL_MAC,decode_nic_reply
from kd11_protocol import command,control_frame
from kd11_lane_time import require_capture_tail
from kd11_rate_budget import require_rate_budget
from kd11_lane_time import LANE_PERIOD_NS
from fractions import Fraction
CASES=[dict(run=4400+i,count=4096,period=16000,expected=86016,analyzer=7-i,sources=[j for j in range(8) if j!=7-i],capture_seconds=8) for i in range(8)]
STATUS='PASS_CAPACITY8_688128_NIC_DATA184_REPLIES_ALL8_ANALYZERS'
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
 count=case['count'];sources=case.get('sources',list(range(7)));expected=case['expected'];seconds=case.get('capture_seconds',6)
 if len(sources)!=7 or len(set(sources))!=7 or set(sources)!=(set(range(8))-{case.get('analyzer',7)}) or expected!=len(sources)*count*3 or not 1<=seconds<=20:raise ValueError('Invalid bounded rotation case')
 if stats.get('status')!='PASS_BOUNDED_NATIVE_CAPTURE' or stats.get('records')!=expected or stats.get('capped') is not False or stats.get('cancelled') is not False:raise ValueError('Native acquisition incomplete')
 if ready.get('status')!='NATIVE_SOCKETS_READY' or ready['started_ns']!=stats['started_ns'] or ready['end_ns']!=stats['started_ns']+seconds*1000000000 or stats['finished_ns']<ready['end_ns']:raise ValueError('Native ready/deadline proof')
 ports=stats.get('ports',[])
 if [p['nic'] for p in ports]!=list(NICS) or any(p['received']!=7*count or p['kernel_packets']!=7*count or p['kernel_drops']!=0 or p['socket_rcvbuf']<8*1024*1024 for p in ports):raise ValueError('Native NIC/kernel count/drop/buffer mismatch')
 if account.get('status')!='PASS_EXACT_STREAM' or account.get('records')!=expected or any(account[k] for k in ('missing','invalid','duplicates','reordered','unexpected','truncated')) or account['unique']!=[[count if i in sources else 0 for i in range(8)]]*3:raise ValueError('Native exact byte/sequence accounting')
 if not 0<=launch_ns<=250000000 or set(busy)!=set(sources) or any(not busy[i]['generator_busy'] or busy[i]['sent']>=count or busy[i]['generator_rejected'] for i in sources):raise ValueError('Simultaneous unfinished-generator proof')
 if not final['analyzer_complete'] or final['analyzer_armed'] or final['analyzer_busy'] or final['run']!=case['run'] or final.get('commands_rejected',0):raise ValueError('Analyzer completion/run')
 if final['counters']['total']!=7*count or final['counters']['good']!=7*count or any(v for k,v in final['counters'].items() if k not in ('total','good')):raise ValueError('Analyzer totals/error/foreign')
 if final['source_good']!=[count if i in sources else 0 for i in range(11)] or final['source_last']!=[count if i in sources else 0 for i in range(11)]:raise ValueError('Analyzer source conservation')
 if set(generators)!=set(sources) or any(g['sent']!=count or g['generator_rejected'] or g['commands_rejected'] or g['generator_busy'] for g in generators.values()):raise ValueError('Generator sent/reject/idle')
 return True

def require_capacity_case(case):
 result=require_rate_budget(case)
 count=case['count'];seconds=case['capture_seconds'];sources=case['sources'];period=case['period'];size=case.get('size',1514)
 if size!=1514 or type(case['run']) is not int or not 1<=case['run']<=0xffffffff or type(case['expected']) is not int or type(count) is not int or not 1<=count<=1000000 or type(seconds) is not int or not 1<=seconds<=20 or case['expected']!=3*7*count:raise ValueError('Invalid capacity capture/count plan')
 if (count-1)*period*min(LANE_PERIOD_NS[i] for i in sources)<=250000000:raise ValueError('Generation shorter than admitted joint launch interval')
 if count*period*max(LANE_PERIOD_NS[i] for i in sources)+600000000>seconds*1000000000:raise ValueError('Insufficient conservative acquisition/start/drain budget')
 # Broadcast delivers every selected source to every output except itself.
 # Reject oversubscription even on virtual outputs whose analyzer is not armed.
 for target in range(11):
  demand=sum((Fraction(10**9,LANE_PERIOD_NS[i]*period)*(size+24)*8 for i in sources if i!=target),Fraction())
  target_period=LANE_PERIOD_NS[target] if target<8 else 8
  if demand>Fraction(8*10**9,target_period):raise ValueError('Offered demand exceeds unobserved flood output byte-clock ceiling')
 return result

def traffic_trial(output):
 for case in CASES:require_capacity_case(case)
 root=Path(__file__).resolve().parent;host=bytes.fromhex(NICS['enp21s0'].replace(':',''));tid=0;records=[]
 # Control-only sockets prevent Python from processing the high-rate data stream.
 with socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(0x88b6)) as control:
  control.bind(('enp21s0',0x88b6));control.settimeout(.05)
  for index,case in enumerate(CASES):
   sources=case['sources'];analyzer=case['analyzer'];seconds=case['capture_seconds']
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
    child=subprocess.Popen([str(root/'kd11_rx_capture'),'--execute','--guarded-local-leases',str(seconds),str(case['expected']+1024),str(paths['data']),str(paths['stats']),str(paths['ready'])],stdin=0,stdout=log,stderr=log,start_new_session=True)
    end=time.monotonic()+1;ready=None
    while time.monotonic()<end:
     if child.poll() is not None:raise ValueError('Native receiver exited before readiness')
     try:ready=json.loads(paths['ready'].read_text())
     except (OSError,ValueError):time.sleep(.005);continue
     break
    if ready is None or ready.get('status')!='NATIVE_SOCKETS_READY':raise ValueError('Native sockets did not become ready')
    if time.monotonic_ns()-ready['started_ns']>250000000:raise ValueError('Native launch readiness stale')
    exchange(analyzer,command('arm',run=case['run'],count=case['count'],size=1514,destination=(1<<48)-1,sources=sum(1<<i for i in sources)),'arm')
    begin=time.monotonic_ns()
    for lane in sources:
     require_capture_tail(case['count'],case['period'],lane,time.monotonic_ns(),ready['end_ns'])
     start=exchange(lane,command('start',run=case['run'],count=case['count'],period=case['period'],size=1514,destination=(1<<48)-1),'start')
     if not start['generator_busy'] or start['generator_rejected']:raise ValueError('Start busy/admission proof')
    launch_ns=time.monotonic_ns()-begin
    if launch_ns>250000000:raise ValueError('Launch span exceeded overlap budget')
    busy={lane:exchange(lane,command('disarm'),'busy-proof') for lane in sources}
    if any(not v['generator_busy'] or v['sent']>=case['count'] for v in busy.values()):raise ValueError('Unfinished concurrent generator proof')
    if child.wait(timeout=seconds+8)!=0:raise ValueError('Native capture failed; see retained stats/log')
    final=exchange(analyzer,command('disarm'),'final')
    generators={lane:exchange(lane,command('stop'),'sent-proof') for lane in sources}
    stats=json.loads(paths['stats'].read_text())
    with paths['data'].open('rb') as data:
     checked=subprocess.run([str(root/'kd11_rx_account'),str(case['run']),'1514',str(case['count']),str(sum(1<<i for i in sources))],stdin=data,capture_output=True,timeout=15)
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
 return dict(status=STATUS,cases=len(CASES),data_frames=sum(c['expected'] for c in CASES),replies=sum(len(x['replies']) for x in records),capture_seconds=sum(c['capture_seconds'] for c in CASES),analyzers=sorted({c['analyzer'] for c in CASES}),period_cycles=16000,scope='Eight rotating-analyzer finite runs; configured flood demand below all11 output byte-clock ceilings. Exact byte/FPGA/NIC/source/kernel conservation required; no line-rate, uninterrupted soak or standalone coldboot qualification')
