#!/usr/bin/env python3
"""Synthetic/replayed readiness controls, no UART/board/real subprocess access."""
import contextlib,copy,io,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import wait_panel_ready as m
from run_afxdp_probe import post_attach_ready
class Windows(unittest.TestCase):
 def case(self,fault=None):
  root=Path(__file__).resolve().parents[1]/'evidence/ekf-quiesced-traffic-hardware-2026-10-22/trial/traffic'
  captures=[json.loads((root/f'receiver-attached-ready-window{i}.json').read_text()) for i in range(2)]
  # Historical wrapper predates explicit version; model current capture output only.
  # Original evidence files stay unchanged. Packet versions are already KD02.
  for capture in captures:
   self.assertTrue(all(p['version']==2 for p in capture['packets']));capture['version']=2
  # Synthetic third settled window; never claimed as physically observed here.
  third=copy.deepcopy(captures[-1]);third['packets']=[dict(p,link_mask=7) for p in third['packets']];captures.append(third)
  if fault=='link':captures[-1]['packets'][0]['link_mask']=6
  if fault=='stale':captures[-1]['generations_advance']=False
  if fault=='gap':captures[-1]['sequence_gaps']=1
  calls=[]
  def capture(cmd,**kw):
   index=len(calls);calls.append(cmd);self.assertEqual(kw['timeout'],10);Path(cmd[cmd.index('--output')+1]).write_text(json.dumps(captures[index]));return subprocess.CompletedProcess(cmd,0,stdout='',stderr='')
  with tempfile.TemporaryDirectory() as d:
   output=Path(d)/'ready.json'
   with patch('sys.argv',['ready','--lock-fd','0','--windows','3','--output',str(output)]),patch.object(m.os,'readlink',return_value='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(m.fcntl,'flock'),patch.object(m.subprocess,'run',capture),contextlib.redirect_stdout(io.StringIO()):rc=m.main()
   result=json.loads(output.read_text())
  self.assertEqual(len(calls),3);self.assertFalse(result['windows'][0]['ready']);self.assertFalse(result['windows'][1]['ready']);return rc,result
 def test_synthetic_third_settled(self):
  rc,r=self.case();self.assertEqual(rc,0);self.assertTrue(r['windows'][2]['ready'])
 def test_bad_third_rejected(self):
  for fault in ('link','stale','gap'):
   with self.subTest(fault=fault):self.assertEqual(self.case(fault)[0],1)
 def test_time_margin_still_strict(self):
  good=dict(rc=0,timeout=False,interrupted=False)
  self.assertTrue(post_attach_ready(good,True,False,15_000_000_000,10_000_000_000))
  self.assertFalse(post_attach_ready(good,True,False,15_000_000_000,11_000_000_001))
  self.assertFalse(post_attach_ready(dict(good,timeout=True),True,False,15_000_000_000,10_000_000_000))
if __name__=='__main__':unittest.main(verbosity=2)
