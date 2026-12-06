"""Owned RX process transport; caller supplies leases, barriers and BPF cleanup."""
import os,re,selectors,signal,subprocess,time
from afxdp_traffic_admission import NICS
class Receivers:
 def __init__(self):self.members={};self.selector=selectors.DefaultSelector();self.closed=False
 def start(self,name,command,lease_fd,env=None):
  if self.closed or name not in NICS or name in self.members:raise ValueError('Unique dedicated receiver required')
  read_fd,write_fd=os.pipe();child_env=dict(os.environ if env is None else env);child_env['KASLI_AFXDP_TEARDOWN_FD']=str(read_fd)
  try:p=subprocess.Popen(command,stdin=lease_fd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(read_fd,),env=child_env)
  except BaseException:os.close(write_fd);raise
  finally:os.close(read_fd)
  m=dict(process=p,ack_fd=write_fd,output=bytearray(),pending=bytearray(),owned=None,deadline_ns=None,ready=False,finished=False,acked=False,eof=False,error=None)
  self.members[name]=m
  try:os.set_blocking(p.stdout.fileno(),False);self.selector.register(p.stdout,selectors.EVENT_READ,name)
  except BaseException:self.close();raise
 def _line(self,m,line):
  if line.startswith(b'OWNERSHIP_CANDIDATE '):
   match=re.fullmatch(rb'OWNERSHIP_CANDIDATE ([1-9][0-9]*) ([1-9][0-9]*)',line)
   if not match or m['owned'] is not None:raise ValueError('Invalid/duplicate owned program marker')
   m['owned']={'program_id':int(match[1]),'ifindex':int(match[2])}
  elif line.startswith(b'RX_DEADLINE_NS '):
   match=re.fullmatch(rb'RX_DEADLINE_NS ([1-9][0-9]*)',line)
   if not match or m['deadline_ns'] is not None:raise ValueError('Invalid/duplicate deadline')
   m['deadline_ns']=int(match[1])
  elif line==b'READY_ZERO_COPY':
   if m['ready'] or m['owned'] is None or m['deadline_ns'] is None:raise ValueError('Invalid/duplicate ready')
   m['ready']=True
  elif line==b'RX_FINISHED_ATTACHED':
   if not m['ready'] or m['finished']:raise ValueError('Invalid/duplicate finish')
   m['finished']=True;m['finished_observed_ns']=time.monotonic_ns()
 def pump(self,timeout=0):
  if self.closed:return
  for key,_ in self.selector.select(min(max(timeout,0),.1)):
   m=self.members[key.data]
   try:data=os.read(key.fileobj.fileno(),4096)
   except BlockingIOError:continue
   if not data:
    self.selector.unregister(key.fileobj);m['eof']=True;continue
   if len(m['output'])+len(data)>1048576:m['error']='Receiver output limit';raise ValueError(m['error'])
   m['output'].extend(data);m['pending'].extend(data)
   while b'\n' in m['pending']:
    line,_,remaining=m['pending'].partition(b'\n');m['pending']=bytearray(remaining)
    try:self._line(m,bytes(line))
    except ValueError as exc:m['error']=str(exc);raise
 def attached(self):return {n:m['ready'] and not m['eof'] and m['process'].poll() is None for n,m in self.members.items()}
 def ack_all(self,barrier):
  if set(self.members)!={p[1] for p in barrier.pairs} or barrier.state!='ACK':raise ValueError('Group final snapshot admission required')
  for n,m in self.members.items():
   if not m['finished'] or m['acked'] or not self.attached()[n]:raise ValueError('Receiver not finished/attached')
  for n,m in self.members.items():
   if not barrier.ack(n,time.monotonic_ns()):raise RuntimeError('ACK deadline/admission failed')
   try:
    if os.write(m['ack_fd'],b'A')!=1:raise RuntimeError('Short ACK write')
    m['acked']=True
   except BaseException:barrier.fail('ACK write failed');raise
 def evidence(self):
  return {n:{k:(bytes(v).decode(errors='replace') if k=='output' else v) for k,v in m.items() if k in ('output','owned','deadline_ns','ready','finished','finished_observed_ns','acked','eof','error')}|{'rc':m['process'].poll()} for n,m in self.members.items()}
 def close(self,grace=2):
  if self.closed:return
  # Close every private pipe first. Never signal a PID not created by this object.
  for m in self.members.values():
   if m['ack_fd'] is not None:os.close(m['ack_fd']);m['ack_fd']=None
  for sig in (signal.SIGTERM,signal.SIGKILL):
   for m in self.members.values():
    if m['process'].poll() is None:
     try:os.killpg(m['process'].pid,sig)
     except ProcessLookupError:pass
   deadline=time.monotonic()+grace
   while any(m['process'].poll() is None for m in self.members.values()) and time.monotonic()<deadline:
    try:self.pump(.02)
    except ValueError:pass
   if all(m['process'].poll() is not None for m in self.members.values()):break
  # Reap and drain late ownership markers before reporting cleanup to caller.
  pending=[n for n,m in self.members.items() if m['process'].poll() is None]
  for _ in range(300):
   if not self.selector.get_map():break
   try:self.pump(.001)
   except ValueError:pass
  for m in self.members.values():m['process'].stdout.close()
  self.selector.close();self.closed=True
  if pending:raise RuntimeError('Owned processes still running: '+str(pending))

def watch_group_command(group,command,lease,timeout,*,cancelled=lambda:False,grace=2):
 """One owned generator/capture command; continuously drain all RX outputs."""
 from run_afxdp_probe import watch
 reason=[None]
 def stop():
  try:
   group.pump(0)
   if cancelled():reason[0]='Cancelled';return True
   states=group.attached()
   if not states or not all(states.values()):reason[0]='Receiver gone';return True
   return False
  except Exception as exc:reason[0]='Receiver protocol: '+str(exc);return True
 if stop():return dict(rc=None,timeout=False,interrupted=True,output='',group_stop_reason=reason[0],command_started=False)
 r=watch(command,lease,timeout,grace=grace,stop=stop)
 stop() # A receiver may exit just as the owned command completes.
 r.update(group_stop_reason=reason[0],command_started=True)
 if reason[0] is not None:r['interrupted']=True
 return r
