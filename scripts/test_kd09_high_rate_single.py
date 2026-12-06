"""Full calibration/proof stage + real singleexecutor, mocked command/receiver I/O."""
import json,shutil,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from kd09_high_rate_stage import HighRateStage
from test_kd09_single_executor import Backend
ROOT=Path(__file__).resolve().parents[1]
class Stage(unittest.TestCase):
 def case(self,fault=None):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);shutil.copy2(ROOT/'evidence/kd09-single-deployment-v1-2026-10-26/deploy/afxdp_rx_probe',root/'afxdp_rx_probe');(root/'hashes.txt').write_text('offline');out=root/'out';out.mkdir();calls=[];reads=[0]
   c=SimpleNamespace(base=ROOT/'scripts',directory=out,lease=0,check_lease=lambda:None)
   def run(cmd):
    if cmd[0]=='ip':return '[{"addr_info":[]}]'
    if cmd[0]=='sysctl':return '1'
    return 'yes' if fault=='policy' else 'no'
   c.run=run
   def bounded(cmd,lease,timeout):
    calls.append(cmd)
    if cmd[0]=='ethtool':
     reads[0]+=1;q=0 if fault=='queue' else 1
     stats={f'rx_queue_{n}_packets':1000 if reads[0]>1 and n==q else 0 for n in range(4)};stats.update(rx_errors=0,rx_missed_errors=0,tx_errors=0);text='\n'.join(k+': '+str(v) for k,v in stats.items())
    else:
     path=Path(cmd[-1]);record=dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='single',source='enp23s0',destination='enp21s0',pairs=[['enp23s0','enp21s0']],count=1000,size_without_fcs=60,requested_pps=1000,generator_result='Result: OK: 1000000(c1+d999999) usec, 1000 (60byte,0frags)\nerrors: 0\n')
     if fault=='calibration':record['count']=999
     path.write_text(json.dumps(record));text=''
    return dict(rc=0,timeout=False,interrupted=False,output=text)
   c.bounded=bounded;native=Backend('crash' if fault=='native' else None)
   from functools import reduce
   from operator import xor
   old_capture=native.capture_packet
   def packet(label):
    raw=old_capture(label)
    if label!='final':return raw
    b=bytearray(raw);at=34+72*2;b[at:at+8]=(int.from_bytes(b[at:at+8],'little')+80000).to_bytes(8,'little');b[-1]=reduce(xor,b[:-1],0);return bytes(b)
   native.capture_packet=packet
   def generate(p,a):native.time=1_250_000_001;return dict(count=100000,size=1514,requested_pps=80000,started_ns=1,ended_ns=native.time,sent=100000)
   native.generate=generate;old_receive=native.receive_results
   def receive():
    lines,rc=old_receive();seq=json.loads(lines[0]);seq.update(expected=100000,unique=100000);fin=json.loads(lines[1]);fin.update(packets=100000,bytes=1514*100000);return [json.dumps(seq),json.dumps(fin)],rc
   native.receive_results=receive
   with patch('kd09_quiesced_single.watch',return_value=dict(rc=1 if fault=='proof_process' else 0,timeout=False,interrupted=False,output='')),patch('kd09_quiesced_single.source_proof',return_value=2 if fault=='proof' else 1),patch('kd09_high_rate_stage.HighRateBackend',return_value=native) as launch:
    if fault:
     with self.assertRaises((ValueError,RuntimeError)):HighRateStage(c,root,ROOT/'evidence/kd09-quiesced-five-hardware-v1-2026-10-27',ROOT/'evidence/kd09-fixture-v2-hardware-v1-2026-10-27').run()
     if fault!='native':launch.assert_not_called()
    else:
     r=HighRateStage(c,root,ROOT/'evidence/kd09-quiesced-five-hardware-v1-2026-10-27',ROOT/'evidence/kd09-fixture-v2-hardware-v1-2026-10-27').run();self.assertEqual(r['result']['count'],100000);self.assertEqual(r['calibration_frames'],1000);launch.assert_called_once()
 def test_success(self):self.case()
 def test_failures(self):
  for fault in ('policy','calibration','queue','proof_process','proof','native'):
   with self.subTest(fault=fault):self.case(fault)
if __name__=='__main__':unittest.main()
