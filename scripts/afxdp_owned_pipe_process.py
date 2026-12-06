"""Owned subprocess/private ACK transport. No NIC or XDP cleanup authority.

Caller must hold and validate device leases before launching a live native
command and must independently inspect owned XDP attachment before/after.
"""
import os,selectors,signal,subprocess,time
class OwnedPipeProcess:
    def __init__(self,command,transcript,lease_fd,env=None):
        self.transcript=transcript;self.buffer=b'';self.ack_fd=None;self.raw=bytearray()
        read_fd,write_fd=os.pipe();self.ack_fd=write_fd
        child_env=dict(os.environ if env is None else env,KASLI_AFXDP_TEARDOWN_FD=str(read_fd))
        try:
            self.process=subprocess.Popen(command,stdin=lease_fd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                env=child_env,pass_fds=(read_fd,),start_new_session=True)
        except BaseException:
            os.close(write_fd);self.ack_fd=None;raise
        finally:os.close(read_fd)
        os.set_blocking(self.process.stdout.fileno(),False)
        self.selector=selectors.DefaultSelector();self.selector.register(self.process.stdout,selectors.EVENT_READ)
    def until(self,state,timeout):
        end=time.monotonic()+timeout
        while self.transcript.state!=state:
            while b'\n' in self.buffer:
                line,self.buffer=self.buffer.split(b'\n',1)
                self.transcript.feed(line.decode('utf-8',errors='strict'))
                if self.transcript.state==state:return
            remaining=end-time.monotonic()
            if remaining<=0:raise TimeoutError('Owned receiver protocol deadline')
            if not self.selector.select(remaining):raise TimeoutError('Owned receiver protocol deadline')
            chunk=os.read(self.process.stdout.fileno(),4096)
            if not chunk:raise ValueError('Owned receiver EOF before required state')
            self.raw.extend(chunk);self.buffer+=chunk
            if len(self.raw)>65536 or len(self.buffer)>16384:raise ValueError('Owned receiver output exceeds bound')
    def ack(self,owned):
        if self.ack_fd is None:raise ValueError('Private ACK already closed')
        self.transcript.ack(owned)
        try:
            if os.write(self.ack_fd,b'A')!=1:raise RuntimeError('Partial private ACK')
        finally:os.close(self.ack_fd);self.ack_fd=None
    def finish(self,timeout):
        end=time.monotonic()+timeout
        self.until('DONE',timeout)
        remaining=end-time.monotonic()
        if remaining<=0:raise TimeoutError('Owned receiver exit deadline')
        code=self.process.wait(timeout=remaining)
        # Any trailing stdout is unrecognized, even after a nominal PASS.
        tail=self.process.stdout.read()
        if self.buffer or tail:raise ValueError('Unexpected trailing native output')
        return self.transcript.finish(code)
    def cancel_process(self):
        # This proves only that our child has exited, never XDP cleanup.
        if self.ack_fd is not None:os.close(self.ack_fd);self.ack_fd=None
        if self.process.poll() is None:
            os.killpg(self.process.pid,signal.SIGTERM)
            try:self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:os.killpg(self.process.pid,signal.SIGKILL);self.process.wait(timeout=2)
        # Preserve late ownership/native cleanup output after cancellation.
        while True:
            try:chunk=os.read(self.process.stdout.fileno(),4096)
            except BlockingIOError:break
            if not chunk:break
            self.raw.extend(chunk)
            if len(self.raw)>65536:break
        self.selector.close();self.process.stdout.close()
        return 'PROCESS_EXITED_XDP_CLEANUP_UNVERIFIED'
