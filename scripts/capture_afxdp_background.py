#!/usr/bin/env python3
"""Bounded passive packet metadata on dedicated NICs; no promiscuous or NIC changes.
AF_PACKET sees outgoing host frames but may not see XDP-redirected incoming frames.
Only outgoing counts can explain FPGA ingress; socket drops invalidate coverage.
"""
import argparse,collections,fcntl,json,os,select,signal,socket,struct,time
from pathlib import Path
NICS=('enp21s0','enp23s0','enp25s0')
def classify(data):
 if len(data)<14:return 'TRUNCATED_ETHERNET'
 eth=int.from_bytes(data[12:14],'big');offset=14;tags=0
 while eth in (0x8100,0x88a8):
  if len(data)<offset+4:return 'TRUNCATED_VLAN'
  tags+=1
  if tags>2:return 'EXCESS_VLAN_DEPTH'
  eth=int.from_bytes(data[offset+2:offset+4],'big');offset+=4
 prefix=('VLAN/'*tags)
 if eth==0x0806:return prefix+'ARP'
 if eth==0x86dd:
  if len(data)<offset+40:return prefix+'TRUNCATED_IPV6'
  return prefix+('IPv6/ICMPv6' if data[offset+6]==58 else 'IPv6/OTHER')
 if eth==0x0800:
  if len(data)<offset+20:return prefix+'TRUNCATED_IPV4'
  ihl=(data[offset]&15)*4
  if data[offset]>>4!=4 or ihl<20 or len(data)<offset+ihl:return prefix+'INVALID_IPV4'
  if int.from_bytes(data[offset+6:offset+8],'big')&0x3fff:return prefix+'IPv4/FRAGMENT'
  if data[offset+9]==17 and len(data)>=offset+ihl+12:
   udp=offset+ihl
   if data[offset+12:offset+20]==bytes.fromhex('c6120001c6120002') and data[udp:udp+4]==struct.pack('!HH',49001,49000) and data[udp+8:udp+12]==bytes.fromhex('be9be955'):return prefix+'PKTGEN_TUPLE'
  return prefix+'IPv4/OTHER'
 return prefix+f'ETHERTYPE_{eth:04x}'
class BackgroundEvents:
 """Bounded host outgoing metadata; excludes test tuple, never wire timing."""
 def __init__(self,limit):
  if type(limit) is not int or not 0<=limit<=4096:raise ValueError('Event limit0..4096 required')
  self.limit=limit;self.events=[];self.omitted=0;self.last_ns=-1
 def take(self,nic,direction,kind,data,stamp):
  if not self.limit or direction!='outgoing' or kind.endswith('PKTGEN_TUPLE'):return
  if nic not in NICS or type(stamp) is not int or stamp<0 or stamp<self.last_ns:raise ValueError('Invalid outgoing event identity/time')
  self.last_ns=stamp
  if len(self.events)>=self.limit:self.omitted+=1;return
  self.events.append(dict(interface=nic,kind=kind,monotonic_ns=stamp,captured_length=len(data),source=data[6:12].hex(),destination=data[:6].hex()))
 def result(self):
  return dict(limit=self.limit,events=self.events,omitted=self.omitted,complete=self.omitted==0,scope='Host AF_PACKET outgoing receipt timestamps, not NIC TX/on-wire timestamps. No packet payload retained; excludes PKTGEN_TUPLE; separate socket coverage checks required.')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--lock-fd',type=int);p.add_argument('--duration',type=float,default=25);p.add_argument('--output',type=Path,required=True);p.add_argument('--background-event-limit',type=int,default=0);p.add_argument('--ready-file',type=Path);a=p.parse_args()
 if not 0<=a.background_event_limit<=4096:p.error('Background event limit0..4096')
 if not 1<=a.duration<=30:p.error('Duration1..30s')
 if not a.execute:print('Dry run: dedicated NIC metadata observer only; no device access');return
 if a.lock_fd is None or os.readlink(f'/proc/self/fd/{a.lock_fd}')!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':p.error('Exact inherited boardlease required')
 fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 cancelled=[False]
 def stop(signum,frame):cancelled[0]=True
 handlers={sig:signal.signal(sig,stop) for sig in (signal.SIGINT,signal.SIGTERM)}
 eventlog=BackgroundEvents(a.background_event_limit)
 sockets={};counts={n:collections.Counter() for n in NICS};samples={};stats={};errors=[];ready_ns=None;started=time.monotonic_ns()
 try:
  for n in NICS:
   s=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(3));sockets[s]=n;s.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,4*1024*1024);s.bind((n,0));s.setblocking(False)
  ready_ns=time.monotonic_ns()
  if a.ready_file is not None:
   with a.ready_file.open('x') as notice:json.dump(dict(ready_monotonic_ns=ready_ns),notice)
  print('READY_PASSIVE_OBSERVER',flush=True);end=time.monotonic()+a.duration
  while not cancelled[0] and time.monotonic()<end:
   ready,_,_=select.select(list(sockets),[],[],min(.05,max(0,end-time.monotonic())))
   for s in ready:
    for _ in range(64):
     try:data,anc,flags,addr=s.recvmsg(2048)
     except BlockingIOError:break
     if flags&socket.MSG_TRUNC:
      if len(errors)<32:errors.append('Truncated socket packet')
      continue
     n=sockets[s];kind=classify(data);direction='outgoing' if addr[2]==socket.PACKET_OUTGOING else 'incoming';key=direction+'/'+kind;counts[n][key]+=1
     eventlog.take(n,direction,kind,data,time.monotonic_ns())
     # Metadata only: no frame payload retained.
     sample=samples.setdefault(n+'/'+key,[])
     if len(sample)<4:sample.append(dict(monotonic_ns=time.monotonic_ns(),captured_length=len(data),source=data[6:12].hex(),destination=data[:6].hex()))
 except Exception as exc:errors.append(str(exc))
 finally:
  for s,n in sockets.items():
   try:
    packets,drops=struct.unpack('II',s.getsockopt(263,6,8));stats[n]=dict(packets=packets,drops=drops)
   except Exception as exc:errors.append(str(exc))
   try:s.close()
   except Exception as exc:errors.append('Socket close failed: '+str(exc))
 if cancelled[0]:errors.append('Capture cancelled')
 result=dict(status='PASS_OBSERVER_CAPTURE' if len(stats)==3 and not errors and not any(x['drops'] for x in stats.values()) else 'FAIL_OBSERVER_COVERAGE',started_monotonic_ns=started,ready_monotonic_ns=ready_ns,finished_monotonic_ns=time.monotonic_ns(),counts={k:dict(v) for k,v in counts.items()},samples=samples,socket_statistics=stats,errors=errors,coverage_complete=len(stats)==3 and all(stats[n]['packets']==sum(counts[n].values()) and stats[n]['drops']==0 for n in stats),scope='Outgoing host metadata only for ingress classification; XDP incoming may bypass AF_PACKET; no wire CRC proof')
 if a.background_event_limit:
  result['background_events']=eventlog.result()
  if not result['background_events']['complete']:errors.append('Background metadata event limit exceeded');result['coverage_complete']=False
 if not result['coverage_complete']:result['status']='FAIL_OBSERVER_COVERAGE'
 try:
  a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
 finally:
  for sig,handler in handlers.items():signal.signal(sig,handler)
 return 0 if result['status']=='PASS_OBSERVER_CAPTURE' else 1
if __name__=='__main__':raise SystemExit(main())
