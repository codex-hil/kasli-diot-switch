"""Bounded sequential KD11 size/burst matrix; no automatic hardware entry point."""
import contextlib,json,select,socket,time
from kd11_physical_runner import NICS,CONTROL_MAC,decode_nic_reply
from kd11_protocol import command,control_frame
from virtual_traffic_vectors import frame
COUNT=128
PERIOD=1_000_000
CASES=[dict(lane=lane,size=size,run=2100+index*8+lane,count=COUNT,period=PERIOD)
       for index,size in enumerate((60,512,1514)) for lane in range(8)]
STATUS='PASS24_CASES_3SIZES_8GENERATORS_9216_NIC_DATA_96_REPLIES'
def expected(case):
 return [frame(case['lane'],case['run'],seq,case['size'],b'\xff'*6)[8:-4] for seq in range(1,case['count']+1)]
def assess(case,received,final,generator):
 want=expected(case);lane=case['lane'];count=case['count']
 if received!=[want]*3:raise ValueError('Exact ordered per-NIC payload conservation failed')
 if not final['analyzer_complete'] or final['analyzer_armed'] or final['analyzer_busy'] or final['run']!=case['run']:raise ValueError('Analyzer completion/run failed')
 c=final['counters']
 if c['total']!=count or c['good']!=count or any(v for k,v in c.items() if k not in ('total','good')):raise ValueError('Analyzer error/foreign/sequence counters')
 if final['source_good']!=[count if i==lane else 0 for i in range(11)] or final['source_last']!=[count if i==lane else 0 for i in range(11)]:raise ValueError('Exact per-source accounting failed')
 if generator['sent']!=count or generator['generator_rejected'] or generator['generator_busy'] or generator['commands_rejected']:raise ValueError('Generator sent/reject/idle accounting failed')
 return True

def traffic_trial(output):
 host=bytes.fromhex(NICS['enp21s0'].replace(':',''));records=[];tid=0
 with contextlib.ExitStack() as stack:
  sockets=[]
  for nic in NICS:
   s=stack.enter_context(socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(3)));s.bind((nic,0));s.setblocking(False);sockets.append(s)
  for index,case in enumerate(CASES):
   lane=case['lane'];analyzer=(lane+1)%8;seen=[[] for _ in sockets];events=[];replies=[]
   def exchange(target,cmd):
    nonlocal tid
    tid+=1;wire=control_frame(target,tid,cmd,host=host);sockets[0].send(wire[8:-4]);reply=None;end=time.monotonic()+2
    try:
     while time.monotonic()<end:
      readable,_,_=select.select(sockets,[],[],min(.05,max(0,end-time.monotonic())))
      for s in readable:
       raw,address=s.recvfrom(4096);port=sockets.index(s);events.append(dict(port=port,packet_type=address[2],raw=raw.hex(),monotonic_ns=time.monotonic_ns()))
       if len(events)>1024:raise ValueError('Bounded case event limit')
       if address[2]==socket.PACKET_OUTGOING:
        if raw!=wire[8:-4]:raise ValueError('Unexpected host traffic while quiesced')
        continue
       if raw[6:12]==CONTROL_MAC and raw[12:18]==b'\x88\xb6KDRP':
        if port!=0 or reply is not None:raise ValueError('Duplicate/misrouted control reply')
        reply=decode_nic_reply(raw,tid,target,host);replies.append(raw.hex())
       elif raw[12:18]==b'\x88\xb5KD11':seen[port].append(raw)
       else:raise ValueError('Unexpected ingress while quiesced')
     if reply is None:raise ValueError('Missing control reply')
     return reply
    finally:(output/f'case-{index}-events.json').write_text(json.dumps(events,indent=2)+'\n')
   exchange(analyzer,command('arm',run=case['run'],count=case['count'],size=case['size'],destination=(1<<48)-1,sources=1<<lane))
   exchange(lane,command('start',run=case['run'],count=case['count'],period=case['period'],size=case['size'],destination=(1<<48)-1))
   final=exchange(analyzer,command('disarm'))
   generator=exchange(lane,command('stop'))
   record=dict(case=case,analyzer=analyzer,snapshot=final,generator_snapshot=generator,replies=replies,received=[[x.hex() for x in rows] for rows in seen])
   (output/f'case-{index}.json').write_text(json.dumps(record,indent=2)+'\n')
   assess(case,seen,final,generator);records.append(record)
 return dict(status=STATUS,cases=24,data_frames=9216,replies=96,frame_sizes=[60,512,1514],frames_per_generator_case=COUNT,generators_simultaneous=False,scope='Finite sequential128-frame bursts at programmed1Mcycle period; not line-rate, soak or simultaneous-generator qualification')
