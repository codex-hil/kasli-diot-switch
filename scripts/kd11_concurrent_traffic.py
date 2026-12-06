"""Finite seven-source fan-in, explicit overlapping-busy and ordered-byte proofs."""
import contextlib,json,select,socket,time
from kd11_physical_runner import NICS,CONTROL_MAC,decode_nic_reply
from kd11_protocol import command,control_frame
from virtual_traffic_vectors import frame
from plan_kd11_concurrent import plan
STATUS='PASS4_CASES_7_CONCURRENT_SOURCES_21504_NIC_DATA_92_REPLIES'
def assess(case,seen,final,generators,busy,launch_span_ns,intervals):
 sources=case['sources'];count=case['count_per_source'];total=count*len(sources)
 if len(seen)!=3 or len(intervals)!=3 or set(generators)!=set(sources) or set(busy)!=set(sources):raise ValueError('Missing source/NIC records')
 if not 0<=launch_span_ns<=250_000_000 or not all(busy[i]['generator_busy'] for i in sources):raise ValueError('Concurrent busy/launch span proof failed')
 for port,rows in enumerate(seen):
  for lane in sources:
   want=[frame(lane,case['run'],seq,case['size'],b'\xff'*6)[8:-4] for seq in range(1,count+1)]
   got=[raw for raw in rows if len(raw)>=20 and raw[19]==lane]
   if got!=want:raise ValueError('Ordered per-source payload/sequence mismatch')
  if len(rows)!=total:raise ValueError('NIC conservation mismatch')
  if set(intervals[port])!=set(sources) or max(intervals[port][i][0] for i in sources)>=min(intervals[port][i][1] for i in sources):raise ValueError('No common observed NIC traffic interval')
 if not final['analyzer_complete'] or final['analyzer_armed'] or final['analyzer_busy'] or final['run']!=case['run']:raise ValueError('Analyzer completion/run')
 c=final['counters']
 if c['total']!=total or c['good']!=total or any(v for k,v in c.items() if k not in ('total','good')):raise ValueError('Analyzer error/foreign accounting')
 if final['source_good']!=[count if i in sources else 0 for i in range(11)] or final['source_last']!=[count if i in sources else 0 for i in range(11)]:raise ValueError('Per-source analyzer conservation')
 for gen in generators.values():
  if gen['sent']!=count or gen['generator_rejected'] or gen['generator_busy'] or gen['commands_rejected']:raise ValueError('Generator sent/reject/idle')
 return True

def traffic_trial(output):
 host=bytes.fromhex(NICS['enp21s0'].replace(':',''));tid=0
 with contextlib.ExitStack() as stack:
  sockets=[]
  for nic in NICS:
   s=stack.enter_context(socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(3)));s.bind((nic,0));s.setblocking(False);sockets.append(s)
  for index,case in enumerate(plan()['cases']):
   seen=[[] for _ in sockets];events=[];replies=[];intervals=[{} for _ in sockets];outgoing=set();pending=None
   def receive(timeout):
    nonlocal pending
    readable,_,_=select.select(sockets,[],[],timeout)
    for s in readable:
     raw,address=s.recvfrom(4096);port=sockets.index(s);now=time.monotonic_ns();events.append(dict(port=port,packet_type=address[2],raw=raw.hex(),monotonic_ns=now))
     if len(events)>6000:raise ValueError('Bounded event limit')
     if address[2]==socket.PACKET_OUTGOING:
      if raw not in outgoing:raise ValueError('Host background while quiesced')
      continue
     if raw[6:12]==CONTROL_MAC and raw[12:18]==b'\x88\xb6KDRP':
      if port!=0 or pending is None or pending['reply'] is not None:raise ValueError('Unexpected/duplicate control reply')
      pending['reply']=decode_nic_reply(raw,pending['tid'],pending['target'],host)
      replies.append(dict(phase=pending['phase'],target=pending['target'],tid=pending['tid'],raw=raw.hex(),monotonic_ns=now))
     elif raw[12:18]==b'\x88\xb5KD11':
      if len(raw)!=case['size'] or raw[19] not in case['sources'] or int.from_bytes(raw[20:24],'big')!=case['run']:raise ValueError('Unexpected data size/source/run')
      seen[port].append(raw);lane=raw[19]
      if lane not in intervals[port]:intervals[port][lane]=[now,now]
      else:intervals[port][lane][1]=now
     else:raise ValueError('Unexpected ingress')
   def exchange(target,cmd,phase):
    nonlocal tid,pending
    tid+=1;raw=control_frame(target,tid,cmd,host=host)[8:-4];outgoing.add(raw);pending=dict(tid=tid,target=target,phase=phase,reply=None)
    sockets[0].send(raw);end=time.monotonic()+2
    while pending['reply'] is None and time.monotonic()<end:receive(min(.01,max(0,end-time.monotonic())))
    if pending['reply'] is None:raise ValueError('Missing control reply')
    reply=pending['reply'];pending=None;return reply
   try:
    exchange(case['analyzer'],command('arm',run=case['run'],count=case['count_per_source'],size=case['size'],destination=(1<<48)-1,sources=case['sources_mask']),'arm')
    begin=time.monotonic_ns()
    for lane in case['sources']:
     started=exchange(lane,command('start',run=case['run'],count=case['count_per_source'],period=case['period_cycles'],size=case['size'],destination=(1<<48)-1),'start')
     if not started['generator_busy'] or started['generator_rejected']:raise ValueError('Start busy/admission proof')
    launch_span=time.monotonic_ns()-begin
    if launch_span>250_000_000:raise ValueError('Launch span exceeded qualified overlap budget')
    busy={lane:exchange(lane,command('disarm'),'busy-proof') for lane in case['sources']}
    if not all(v['generator_busy'] for v in busy.values()):raise ValueError('Generators did not overlap at busy proof')
    # Capture a bounded tail after all launches. Slowest enabled lane is finite3.84s; this tail starts after all launches.
    end=time.monotonic()+4
    while time.monotonic()<end:receive(min(.01,max(0,end-time.monotonic())))
    final=exchange(case['analyzer'],command('disarm'),'final')
    generators={lane:exchange(lane,command('stop'),'sent-proof') for lane in case['sources']}
    record=dict(case=case,launch_span_ns=launch_span,busy_snapshots=busy,snapshot=final,generator_snapshots=generators,intervals=intervals,replies=replies,received=[[x.hex() for x in rows] for rows in seen])
    (output/f'concurrent-{index}.json').write_text(json.dumps(record,indent=2)+'\n')
    assess(case,seen,final,generators,busy,launch_span,intervals)
   finally:(output/f'concurrent-{index}-events.json').write_text(json.dumps(events,indent=2)+'\n')
 return dict(status=STATUS,cases=4,data_frames=21504,replies=92,simultaneous_sources=7,frame_sizes=[512,1514],scope='Low-rate bounded seven-source fan-in, native busy snapshots plus kernel arrival interleaving; not line-rate, wire timing or soak proof')
