"""Two finite kernel-delivered L2 probes under an existing native owner; no CLI.

No XDP/RSS/link configuration or resets. Requires an outer leased harness.
"""
import fcntl,os,select,socket,struct,time,uuid
from pathlib import Path
NICS={'enp21s0':'00:c0:88:01:f6:40','enp23s0':'00:c0:88:01:f6:42','enp25s0':'00:c0:88:01:f6:44'}
DEST='enp21s0';SOURCES=('enp23s0','enp25s0');MARK=b'KD9RECOV';TYPE=0x88b5

def environment(lease):
 if os.geteuid()!=0 or socket.gethostname()!='CODEX-HIL-STATION1' or os.readlink('/proc/self/fd/'+str(lease))!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':raise ValueError('Exact root host and inherited lease required')
 fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
 if [(Path('/sys/bus/usb/devices/1-1')/n).read_text().strip() for n in ('idVendor','idProduct')]!=['0403','6011']:raise ValueError('USB identity mismatch')
 for n,m in NICS.items():
  if (Path('/sys/class/net')/n/'address').read_text().strip()!=m or (Path('/sys/class/net')/n/'operstate').read_text().strip()!='up':raise ValueError('NIC identity/link mismatch')

def frame(src,run,case):
 b=bytes.fromhex(NICS[DEST].replace(':',''))+bytes.fromhex(NICS[src].replace(':',''))+struct.pack('!H',TYPE)+MARK+run+struct.pack('!I',case)
 return b+bytes(60-len(b))

def probe(lease,owned,attached,phase,*,budget_ns=750_000_000):
 if phase not in ('calibration','recovery') or type(owned) is not int or owned<=0 or budget_ns!=750_000_000:raise ValueError('Closed probe phase/owner/budget required')
 started=time.monotonic_ns();deadline=started+budget_ns;sockets=[];cases=[]
 def check():
  if time.monotonic_ns()>=deadline:raise ValueError('Probe deadline expired')
  if attached(owned) is not True:raise ValueError('Native owner lost during probe')
  if time.monotonic_ns()>=deadline:raise ValueError('Ownership inspection exceeded probe budget')
 try:
  environment(lease);check();run=uuid.uuid4().bytes
  rx=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(TYPE));sockets.append(rx);rx.bind((DEST,0));rx.setblocking(False)
  for case,src in enumerate(SOURCES):
   check();tx=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(TYPE));sockets.append(tx);tx.bind((src,0));tx.setblocking(False)
   sent=frame(src,run,case)
   if tx.send(sent)!=len(sent):raise ValueError('Short probe send')
   seen=[];end=min(deadline,time.monotonic_ns()+100_000_000)
   while time.monotonic_ns()<end:
    ready,_,_=select.select([rx],[],[],max(0,(end-time.monotonic_ns())/1e9))
    if not ready:continue
    data,addr=rx.recvfrom(65535)
    if addr[2]==socket.PACKET_OUTGOING:continue
    if len(data)>=38 and data[14:22]==MARK and data[22:38]==run:
     if data!=sent:raise ValueError('Wrong/corrupt probe payload or case')
     seen.append(data.hex())
     if len(seen)>1:raise ValueError('Duplicate probe')
   if len(seen)!=1:raise ValueError('Kernel probe delivery absent')
   cases.append(dict(source=src,destination=DEST,size_without_fcs=60,sent_hex=sent.hex(),received_hex=seen))
  check();ended=time.monotonic_ns()
  if ended>deadline:raise ValueError('Probe exceeded budget')
  result=dict(status='PASS_TWO_ATTACHED_L2_PROBES',phase=phase,owned=owned,started_ns=started,ended_ns=ended,cases=cases,scope='Two directed60Bkernel-delivered frames while native owner active; no assumption about RSS queue, no sustained/all-path proof')
 finally:
  for s in reversed(sockets):s.close()

 closed=time.monotonic_ns()
 if closed>deadline:raise ValueError('Probe socket cleanup exceeded budget')
 result['ended_ns']=closed
 return result
