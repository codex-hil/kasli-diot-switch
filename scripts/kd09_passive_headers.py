"""Bounded non-promiscuous AF_PACKET observer. No transmit/reset/configuration.
Requires outer sorted EKF+DIOT locks; canonical remote board lease on stdin.
"""
import argparse,fcntl,json,os,selectors,socket,struct,time
from pathlib import Path
from plan_ekf_quiesce import NICS

def classify(raw):
 if len(raw)<14:return dict(protocol='TRUNCATED_ETHERNET')
 et=int.from_bytes(raw[12:14],'big');off=14;tags=[]
 while et in (0x8100,0x88a8) and len(tags)<2:
  if len(raw)<off+4:return dict(protocol='TRUNCATED_VLAN')
  tags.append(int.from_bytes(raw[off:off+2],'big')&4095);et=int.from_bytes(raw[off+2:off+4],'big');off+=4
 r=dict(destination=raw[:6].hex(':'),source=raw[6:12].hex(':'),ethertype=et,vlans=tags,protocol={0x806:'ARP',0x88cc:'LLDP',0x888e:'EAPOL'}.get(et,'OTHER'))
 if et==0x800 and len(raw)>=off+20 and raw[off]>>4==4:
  ihl=(raw[off]&15)*4;r['protocol']='IPv4';r['ip_protocol']=raw[off+9]
  if ihl>=20 and len(raw)>=off+ihl+4 and not int.from_bytes(raw[off+6:off+8],'big')&0x1fff and r['ip_protocol'] in (6,17):r['ports']=list(struct.unpack('!HH',raw[off+ihl:off+ihl+4]))
 if et==0x86dd and len(raw)>=off+40 and raw[off]>>4==6:
  r.update(protocol='IPv6',next_header=raw[off+6])
  if r['next_header']==58 and len(raw)>off+40:r['icmpv6_type']=raw[off+40]
  if r['next_header'] in (6,17) and len(raw)>=off+44:r['ports']=list(struct.unpack('!HH',raw[off+40:off+44]))
 return r

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--ready-notice',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if not a.execute:print('Dry run: passive20s,3dedicatedNICs,max256headers; no device access');return
 if os.geteuid()!=0 or socket.gethostname()!='CODEX-HIL-STATION1' or os.readlink('/proc/self/fd/0')!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':raise ValueError('Exact root host/board lease required')
 fcntl.flock(0,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for n,(mac,_) in NICS.items():
  if Path('/sys/class/net',n,'address').read_text().strip()!=mac:raise ValueError('NIC identity mismatch')
 if a.output.exists():raise FileExistsError(a.output)
 if a.ready_notice is not None and a.ready_notice.exists():raise FileExistsError(a.ready_notice)
 sel=selectors.DefaultSelector();sockets=[];rows=[];start=time.monotonic_ns();end=start+20_000_000_000;result=dict(status='FAILED',rows=rows)
 try:
  for n in NICS:
   s=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(3));sockets.append(s);s.bind((n,0));s.setblocking(False);sel.register(s,selectors.EVENT_READ,n)
  if a.ready_notice is not None:
   with a.ready_notice.open('x') as notice:json.dump(dict(status='PASSIVE_SOCKETS_READY',ready_ns=time.monotonic_ns(),end_ns=end,interfaces=list(NICS)),notice)
  while time.monotonic_ns()<end and len(rows)<256:
   for key,_ in sel.select(min(.1,max(0,(end-time.monotonic_ns())/1e9))):
    raw,address=key.fileobj.recvfrom(128)
    rows.append(dict(interface=key.data,monotonic_ns=time.monotonic_ns(),packet_type=address[2],captured_length=len(raw),header_hex=raw[:64].hex(),decoded=classify(raw)))
    if len(rows)>=256:break
  stats={}
  for s in sockets:
   packets,drops=struct.unpack('II',s.getsockopt(263,6,8));stats[s.getsockname()[0]]=dict(packets=packets,drops=drops)
  result.update(status='PASS_BOUNDED_PASSIVE_OBSERVATION',started_ns=start,ended_ns=time.monotonic_ns(),capped=len(rows)==256,socket_statistics=stats,scope='Kernel-visible selected traffic only; no promiscuity/XDP changes, no full wire/FPGA attribution; first64bytes may include protocol data')
 finally:
  for s in sockets:s.close()
  sel.close();a.output.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
