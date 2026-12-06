"""Bounded owned-child text transport; no hardware commands or board discovery.
Caller supplies explicit argv, inherited lease and private ACK pipe. Never attaches
or detaches XDP; cancellation kills only the child process group it created.
"""
import os,selectors,signal,subprocess,time
class OwnedProcess:
 def __init__(self,argv,lease_fd,env=None):
  self.read_fd,self.write_fd=os.pipe();self.buffer=bytearray();self.closed=False;self.acked=False
  e=dict(os.environ if env is None else env);e['KASLI_AFXDP_TEARDOWN_FD']=str(self.read_fd)
  try:self.child=subprocess.Popen(argv,stdin=lease_fd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(self.read_fd,),env=e,start_new_session=True)
  except BaseException:
   os.close(self.read_fd);os.close(self.write_fd);raise
  os.close(self.read_fd);self.selector=selectors.DefaultSelector();self.errors=bytearray()
  for f in (self.child.stdout,self.child.stderr):os.set_blocking(f.fileno(),False);self.selector.register(f,selectors.EVENT_READ)
 def line(self,deadline_ns):
  while True:
   if b'\n' in self.buffer:
    line,_,rest=self.buffer.partition(b'\n');self.buffer=bytearray(rest);return line.decode('ascii')
   if len(self.buffer)>8192:raise ValueError('Native line too long')
   remaining=(deadline_ns-time.monotonic_ns())/1e9
   if remaining<=0:raise TimeoutError('Owned child line deadline')
   if not self.selector.get_map():raise EOFError('Incomplete owned child output')
   for key,_ in self.selector.select(min(remaining,.1)):
    block=os.read(key.fileobj.fileno(),4096)
    if not block:self.selector.unregister(key.fileobj);continue
    target=self.buffer if key.fileobj is self.child.stdout else self.errors;target.extend(block)
    if len(target)>65536:raise ValueError('Bounded child output exceeded')
 def ack(self):
  if self.closed or self.acked or self.child.poll() is not None:raise ValueError('Invalid private ACK lifetime')
  os.write(self.write_fd,b'A');self.acked=True
 def close(self,timeout_s=1):
  if self.closed:return self.child.poll() is not None
  try:
   if self.child.poll() is None:
    os.killpg(self.child.pid,signal.SIGTERM)
    try:self.child.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:os.killpg(self.child.pid,signal.SIGKILL);self.child.wait(timeout=timeout_s)
   return self.child.poll() is not None
  finally:
   os.close(self.write_fd);self.selector.close();self.child.stdout.close();self.child.stderr.close();self.closed=True
