#!/usr/bin/env python3
"""Real wrapper callbacks/private pipe, mocked hardware/tool subprocesses."""
import contextlib,io,json,os,signal,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import run_afxdp_probe as m
class StableCLI(unittest.TestCase):
 def case(self,fault=None):
  fixture=json.loads((Path(__file__).resolve().parents[1]/'evidence/afxdp-probe-hardware-2026-10-21/before-ready-window0.json').read_text());fds=[];nic_reads=[0];events=[]
  with tempfile.TemporaryDirectory() as temp:
   base=Path(temp);probe=base/'probe';probe.touch();output=base/'result.json';notice=base/'notice.json'
   def watch(cmd,lease,timeout,**kw):
    cmd=list(map(str,cmd));events.append(cmd);r=dict(rc=0,timeout=False,interrupted=False,output='',ready_called=False,ready_error=None,finish_called=False,finish_error=None)
    if '--inspect' in cmd:r['output']=json.dumps(dict(ifindex=5,prog_id=0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0))
    elif any('wait_panel_ready.py' in x for x in cmd):
     target=Path(cmd[cmd.index('--output')+1]);capture=target.with_name(target.stem+'-window0.json');capture.write_text(json.dumps(fixture));target.write_text(json.dumps(dict(windows=[dict(capture=str(capture),ready=True)])))
     if fault=='not-ready' and '--windows' in cmd:r['rc']=1
    elif any('capture_panel_counters.py' in x for x in cmd):
     Path(cmd[cmd.index('--output')+1]).write_text(json.dumps(fixture))
     if fault=='after-fpga':r['rc']=1
    elif cmd[0]=='ethtool':
     nic_reads[0]+=1
     value=10 if nic_reads[0]==1 else (9 if fault=='nic-reset' else 10)
     r['output']=f'rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\nrx_queue_2_packets: {value}\n'
     if fault=='before-nic' and nic_reads[0]==1:r['timeout']=True
    elif '--execute' in cmd:
     readfd=int(kw['env']['KASLI_AFXDP_TEARDOWN_FD']);fds.append(readfd);self.assertEqual(kw['pass_fds'],(readfd,));self.assertEqual(os.fstat(readfd).st_mode&0o170000,0o010000)
     try:
      r['ready_called']=True;kw['on_ready'](lambda:True,time.monotonic_ns()+15_000_000_000)
      self.assertTrue(notice.exists())
      if fault=='cancel':signal.getsignal(signal.SIGTERM)(signal.SIGTERM,None)
      if fault!='missing-finish':
       r['finish_called']=True
       if fault=='ack-write':
        with patch.object(m.os,'write',side_effect=OSError('ACK pipe failed')):kw['on_finish'](lambda:True)
       else:kw['on_finish'](lambda:fault!='receiver-gone')
       self.assertEqual(os.read(readfd,1),b'A')
     except Exception as exc:
      r['rc']=1;r['finish_error' if r['finish_called'] else 'ready_error']=str(exc)
     score=dict(sequence_status='PASS_SEQUENCES',expected=1000,unique=1000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0)
     r['output']='OWNERSHIP_CANDIDATE 42 5\n'+json.dumps(score)+'\n'+json.dumps(dict(status='PASS_RX_PROBE',zero_copy=True,cleanup_ok=True))
    else:raise AssertionError(cmd)
    return r
   argv=['probe','--execute','--probe',str(probe),'--interface','enp21s0','--duration-ms','15000','--count','1000','--size','60','--source-mac','00:11:22:33:44:55','--ready-notice',str(notice),'--stable-snapshots','--lock-fd','0','--output',str(output)]
   with patch('sys.argv',argv),patch.object(m.os,'geteuid',return_value=0),patch.object(m.os,'readlink',return_value='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(m.fcntl,'flock'),patch.object(m,'watch',watch),contextlib.redirect_stdout(io.StringIO()):rc=m.main()
   result=json.loads(output.read_text())
   for fd in fds:
    with self.assertRaises(OSError):os.fstat(fd)
   return rc,result,events
 def test_success(self):
  rc,r,_=self.case();self.assertEqual(rc,0);self.assertTrue(r['stable_snapshots']['ack_sent']);self.assertEqual(r['stable_snapshots']['nic_delta']['rx_queue_2_packets'],0)
 def test_faults(self):
  for fault in ('not-ready','before-nic','after-fpga','nic-reset','missing-finish','cancel','ack-write','receiver-gone'):
   with self.subTest(fault=fault):
    rc,r,events=self.case(fault);self.assertEqual(rc,1);self.assertFalse(r['stable_snapshots'].get('ack_sent',False));self.assertTrue(r['restored_links_ready']);self.assertEqual(r['after_cleanup']['prog_id'],0)
if __name__=='__main__':unittest.main(verbosity=2)
