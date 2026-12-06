import copy,json,unittest
from pathlib import Path
from functools import reduce
from operator import xor
from decode_panel_rx_spacing import StreamDecoder
from kd09_cycle_baseline_window import qualify
from afxdp_fanin_live import LinkNotReady
ROOT=Path(__file__).resolve().parents[1]
class Window(unittest.TestCase):
 def failed(self):return json.loads((ROOT/'evidence/kd09-cycle-hardware-v1-2026-10-27/results/transaction/cycle-baseline-1-kd9.json').read_text())
 def test_actual7to0capture_not_sliced(self):
  c=self.failed()
  with self.assertRaises(LinkNotReady):qualify(c)
 def test_actual_restored_ready_window(self):
  c=json.loads((ROOT/'evidence/kd09-cycle-hardware-v1-2026-10-27/results/final-ready-window0.json').read_text());self.assertEqual(qualify(c)['status'],'WHOLE_PRELOAD_KD09_WINDOW_STABLE')
 def test_crc_fatal_before_link_not_ready(self):
  c=self.failed();b=bytearray.fromhex(c['raw_hex']);b[10]^=1;c['raw_hex']=b.hex()
  try:qualify(c)
  except LinkNotReady:self.fail('CRC error classified as settling')
  except ValueError:pass
  else:self.fail('Corrupt raw admitted')
 def test_synthetic_all_up_mask_cannot_hide_reset_history(self):
  c=self.failed();raw=bytes.fromhex(c['raw_hex']);parts=[]
  for i in range(0,len(raw),1371):
   b=bytearray(raw[i:i+1371]);b[4]=7;b[-1]=reduce(xor,b[:-1],0);parts.append(bytes(b))
  c['raw_hex']=b''.join(parts).hex();c['packets']=StreamDecoder().feed(b''.join(parts))
  try:qualify(c)
  except LinkNotReady:self.fail('All-UP reset history incorrectly retryable')
  except ValueError:pass
  else:self.fail('Reset/inactive history admitted')
if __name__=='__main__':unittest.main()
