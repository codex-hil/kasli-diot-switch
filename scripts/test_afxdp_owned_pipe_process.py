#!/usr/bin/env python3
"""Real child/pipe tests. Fake native output; no BPF/socket/device actions."""
import json,os,sys
from afxdp_owned_pipe_process import OwnedPipeProcess
from afxdp_two_source_transcript import Transcript
S=[('a','00:c0:88:01:f6:42'),('b','00:c0:88:01:f6:44')]
rows=[dict(source_index=i,source_mac=m,expected=100,unique=100,missing=0,duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0) for i,(_,m) in enumerate(S)]
rows += [dict(two_source_status='COMPLETE',integrity=True,both_progress=True,missing=0,unclaimed_foreign=0,unclaimed_wrong_source=0,unclaimed_malformed=0),dict(status='OBSERVED_TWO_SOURCE_RX',stage='pre_detach_snapshot',zero_copy=True,packets=200,bytes=302800,malformed=0,statistics_valid=True,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0,cleanup_ok=True)]
fixture='''import os,time,json
print('OWNERSHIP_CANDIDATE 42 5',flush=True)
print('RX_DEADLINE_NS 20000000000',flush=True)
print('READY_ZERO_COPY',flush=True)
{action}
'''
for mode in ('success','eof','hang','trailing'):
 action="print('RX_FINISHED_ATTACHED',flush=True)\nassert os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)==b'A'\n"
 action+='\n'.join('print('+repr(json.dumps(r))+',flush=True)' for r in rows)
 if mode=='eof':action='raise SystemExit(0)'
 if mode=='hang':action='time.sleep(30)'
 if mode=='trailing':action+="\nprint('UNEXPECTED',flush=True)"
 fd=os.open(os.devnull,os.O_RDONLY)
 p=OwnedPipeProcess([sys.executable,'-u','-c',fixture.format(action=action)],Transcript(S,5),fd)
 os.close(fd)
 try:
  p.until('READY',2)
  try:p.ack(42)
  except ValueError:pass
  else:raise AssertionError('Early private ACK admitted')
  if mode=='hang':
   try:p.until('FINISHED',.05)
   except TimeoutError:pass
   else:raise AssertionError('Timeout absent')
  elif mode=='eof':
   try:p.until('FINISHED',2)
   except ValueError:pass
   else:raise AssertionError('Early EOF admitted')
  else:
   p.until('FINISHED',2);p.ack(42)
   try:result=p.finish(2)
   except ValueError:assert mode=='trailing'
   else:assert mode=='success' and result['a']['unique']==100
 finally:
  assert p.cancel_process()=='PROCESS_EXITED_XDP_CLEANUP_UNVERIFIED'
  assert p.process.poll() is not None
 print('PASS owned real process/private pipe',mode)
