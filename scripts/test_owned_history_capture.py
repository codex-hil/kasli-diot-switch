#!/usr/bin/env python3
import os,subprocess,sys,tempfile,time
from pathlib import Path
from owned_history_capture import OwnedHistoryCapture
code='''import argparse,json,os,signal,time
p=argparse.ArgumentParser();p.add_argument('mode');p.add_argument('--ready-fd',type=int);a=p.parse_args()
if a.mode=='early':raise SystemExit(4)
if a.mode=='timeout':time.sleep(30)
if a.mode=='ignore':signal.signal(signal.SIGTERM,signal.SIG_IGN)
now=time.monotonic_ns();row=dict(status='UART_CAPTURE_READY',pid=os.getpid(),started_ns=now,end_ns=now+150000000)
if a.mode=='badpid':row['pid']+=1
if a.mode=='stale':row['started_ns']=0;row['end_ns']=150000000
if a.mode=='malformed':row['status']='BAD'
os.write(a.ready_fd,(json.dumps(row)+'\\n').encode());os.close(a.ready_fd)
time.sleep(30 if a.mode=='ignore' else .15)
raise SystemExit(7 if a.mode=='failed' else 0)
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'child.py').write_text(code);fd=os.open(os.devnull,os.O_RDONLY)
 sentinel=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)'],start_new_session=True)
 before=len(os.listdir('/proc/self/fd'))
 try:
  for mode in ('success','early','timeout','badpid','stale','malformed','failed','ignore'):
   obj=None
   try:
    obj=OwnedHistoryCapture([sys.executable,str(p/'child.py'),mode],fd,p/(mode+'.log'),duration_s=.15,ready_timeout_s=.1 if mode=='timeout' else 2)
    if mode=='ignore':
     start=time.monotonic();assert obj.cancel() and time.monotonic()-start<4.5
    else:obj.wait()
   except (RuntimeError,ValueError,TimeoutError):assert mode not in ('success','ignore'),mode
   else:assert mode in ('success','ignore'),mode
   finally:
    if obj is not None:assert obj.cancel()
   assert sentinel.poll() is None,'Unrelated process touched'
  assert len(os.listdir('/proc/self/fd'))==before,'FD leak'
 finally:os.close(fd);sentinel.terminate();sentinel.wait(timeout=2)
print('PASS owned UART process: success+7failure/cancel modes, forced kill, no FD leak, unrelated process survives; no hardware')
