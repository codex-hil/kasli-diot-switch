#!/usr/bin/env python3
"""Actual backend+child pipes; all privileged tools/leases/packet data synthetic."""
import json,os,sys,tempfile,time
from pathlib import Path
from functools import reduce
from operator import xor
from unittest.mock import patch
import afxdp_fanin_live as live
from afxdp_owned_pipe_process import OwnedPipeProcess
from afxdp_fanin_contract import plan
from afxdp_fanin_executor import execute,CleanupUnknown
from decode_panel_trace import StreamDecoder
P=plan('fanin-overload-100','enp23s0','enp21s0');S=[s for s,_ in P['pairs']];BANKS={'enp23s0':2,'enp25s0':1}
def extend7(b,gen):
 p=bytearray(b'KD\x07'+b[3:22]);p+=gen.to_bytes(4,'little')*3;p+=b[22:]
 for _ in range(3):p+=b''.join(v.to_bytes(8,'little') for v in (100000+gen*1000,10,1,1,1,0,0,0))
 return p

def wire(seq,gen,final):
 b=bytearray(b'KD\x06'+bytes([seq,7,128]));b+=gen.to_bytes(4,'little')*4
 for p in range(3):b+=(100 if final and p in (1,2) else 0).to_bytes(8,'little')+bytes(64)
 for v in (100 if final else 0,0,0,0):b+=v.to_bytes(8,'little')
 b+=(100 if final else 0).to_bytes(8,'little')+bytes(88)+bytes(32)
 b=extend7(b,gen);b[2]=8;b+=bytes([0,5,0,0,0,0,0,0])+bytes(448);b.append(reduce(xor,b,0));return bytes(b)
for mode in ('success','finalcapture','foreign'):
 with tempfile.TemporaryDirectory(prefix='diot-fanin-process-') as d:
  root=Path(d);state=root/'simulated-xdp-id';state.write_text('0');fd=os.open(os.devnull,os.O_RDONLY);captures=[0]
  def watch(cmd,lease,timeout,**kwargs):
   output='';rc=0
   if '--inspect' in cmd:
    owner=int(state.read_text());output=json.dumps(dict(ifindex=5,prog_id=owner,drv_prog_id=owner,skb_prog_id=0,hw_prog_id=0))
   elif cmd[0]=='ethtool':output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\n'
   elif 'wait_panel_ready.py' in cmd[1]:
    notice={'status':'PASS_FRESH_READY_WINDOW'};Path(cmd[cmd.index('--output')+1]).write_text(json.dumps(notice));output=json.dumps(notice)
   elif 'capture_panel_counters.py' in cmd[1]:
    path=Path(cmd[cmd.index('--output')+1]);is_final=path.name.startswith('final-')
    if mode=='finalcapture' and is_final:return dict(rc=1,timeout=False,interrupted=False,output='injected final capture error')
    i=captures[0];captures[0]+=1;raw=wire(i*2,i*2+1,is_final)+wire(i*2+1,i*2+2,is_final)
    decoder=StreamDecoder();records=decoder.feed(raw)
    path.write_text(json.dumps(dict(version=8,status='VALID_COUNTER_PACKETS',raw_hex=raw.hex(),packets=records)))
   elif 'panel_pktgen_calibrate.py' in cmd[1]:
    path=Path(cmd[cmd.index('--output')+1]);path.write_text(json.dumps(dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='fanin',pairs=[list(x) for x in P['pairs']],count=100,size_without_fcs=1514,requested_pps=80000,generator_cpu_assignment=[dict(source=s,cpu=i) for i,s in enumerate(S)],generator_results={s+'@kasli':'started: 100us stopped: 1400us\nerrors: 0\nResult: OK: 1300 usec, 100 (1514byte,0frags)' for s in S})))
   else:raise AssertionError(cmd)
   return dict(rc=rc,timeout=False,interrupted=False,output=output)
  rows=[dict(source_index=i,source_mac=live.NICS[s][0],expected=100,unique=50,missing=50,duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0) for i,s in enumerate(S)]
  rows += [dict(two_source_status='INCOMPLETE',integrity=True,both_progress=True,missing=100,unclaimed_foreign=0,unclaimed_wrong_source=0,unclaimed_malformed=0),dict(status='OBSERVED_TWO_SOURCE_RX',stage='pre_detach_snapshot',zero_copy=True,packets=100,bytes=151400,malformed=0,statistics_valid=True,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0,cleanup_ok=True)]
  def process(command,transcript,lease):
   code='import os,time,pathlib\np=pathlib.Path('+repr(str(state))+')\np.write_text('+repr('99' if mode=='foreign' else '42')+')\n'
   code+="print('OWNERSHIP_CANDIDATE 42 5',flush=True)\nprint('RX_DEADLINE_NS '+str(time.monotonic_ns()+12000000000),flush=True)\nprint('READY_ZERO_COPY',flush=True)\ntime.sleep(12)\nprint('RX_FINISHED_ATTACHED',flush=True)\n"
   code+="assert os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)==b'A'\np.write_text('0')\n"
   code+='\n'.join('print('+repr(json.dumps(row))+',flush=True)' for row in rows)
   return OwnedPipeProcess([sys.executable,'-u','-c',code],transcript,lease)
  try:
   with patch.object(live,'watch',watch),patch.object(live,'OwnedPipeProcess',process),patch.object(live,'source_proof',return_value=1),patch.object(live,'capture_static',return_value=({},{},{})),patch.object(live,'compare_static',return_value={'status':'PASS_OBSERVED_STATIC_POLICY'}):
    b=live.LiveBackend(P,'/bin/true',root/'result',fd,{s:root/'fake-proof' for s in S},uart_version=8);b.assert_lease=lambda:True
    try:result=execute(P,b,BANKS)
    except CleanupUnknown:assert mode in ('foreign','finalcapture')
    else:
     assert mode=='success' and result['status']=='PASS_EXACT_FANIN_ACCOUNTING'
     diag=json.loads((root/'result/kd08-diagnostics-delta.json').read_text());assert diag['ports'][0]['causes']['data_only']==100 and diag['tx_overflow']==[100,0,0]
    if mode=='foreign':assert state.read_text()=='99', 'Foreign attachment was modified'
    if mode=='finalcapture':assert b.receiver.transcript.state=='FINISHED' and b.receiver.ack_fd is None
    assert b.receiver.process.poll() is not None
  finally:os.close(fd)
 print('PASS actual backend/real child with synthetic privileged peers',mode)
