#!/usr/bin/env python3
"""Synthetic capture only. Retry link settling, not corruption or faults."""
import json,tempfile
from pathlib import Path
from types import SimpleNamespace
from functools import reduce
from operator import xor
from decode_panel_rx_tx import StreamDecoder
from afxdp_fanin_live import LiveBackend,LinkNotReady

def capture(link,corrupt=False):
 raw=b''
 for seq in range(2):
  b=bytearray(b'KD\x05'+bytes([seq,link,128]));b+=(seq+1).to_bytes(4,'little')*4;b+=bytes(248);b.append(reduce(xor,b,0));raw+=b
 decoder=StreamDecoder();packets=decoder.feed(raw)
 if corrupt:raw=raw[:-1]+bytes([raw[-1]^1])
 return dict(version=5,status='VALID_COUNTER_PACKETS',packets=packets,raw_hex=raw.hex())
for mode in ('settle','never','corrupt','deadline','final'):
 with tempfile.TemporaryDirectory() as d:
  b=object.__new__(LiveBackend);b.directory=Path(d);b.base=Path('/fake');b.lease=0;b.receiver=SimpleNamespace(transcript=SimpleNamespace(owned=42,deadline=20_000_000_000));b.attached=lambda owned:True;b.now=lambda:12_000_000_000 if mode=='deadline' else 0
  b.nic=lambda:dict(rx_errors=0,rx_missed_errors=0,tx_errors=0)
  calls=[]
  def tool(cmd,timeout):
   calls.append(cmd);p=Path(cmd[cmd.index('--output')+1]);p.write_text(json.dumps(capture(7 if mode=='settle' and len(calls)>1 else 6,mode=='corrupt')))
  b.tool=tool
  try:b.capture_packet('final' if mode=='final' else 'baseline')
  except ValueError:assert mode!='settle'
  else:assert mode=='settle'
  assert len(calls)=={'settle':2,'never':3,'corrupt':1,'deadline':0,'final':1}[mode]
 print('PASS bounded baseline settling',mode)
