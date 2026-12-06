#!/usr/bin/env python3
"""Check actual backend NIC-read ordering with synthetic I/O/receiver."""
import tempfile,json
from pathlib import Path
from types import SimpleNamespace
from functools import reduce
from operator import xor
from decode_panel_rx_tx import StreamDecoder
from afxdp_fanin_live import LiveBackend
with tempfile.TemporaryDirectory() as d:
 b=object.__new__(LiveBackend);b.directory=Path(d);b.base=Path('/fake');b.lease=0
 alive=[True];calls=[];b.receiver=SimpleNamespace(transcript=SimpleNamespace(owned=42,deadline=20_000_000_000));b.attached=lambda _:alive[0];b.now=lambda:0
 b.nic_before=None;b.nic_after=None
 def nic():assert alive[0];calls.append('nic');return dict(rx_errors=0,rx_missed_errors=0,tx_errors=0,rx_queue_1_packets=len(calls))
 b.nic=nic
 def tool(cmd,timeout):
  calls.append('capture');raw=b''
  for seq in range(2):
   packet=bytearray(b'KD\x05'+bytes([seq,7,128]));packet+=(seq+1).to_bytes(4,'little')*4;packet+=bytes(248);packet.append(reduce(xor,packet,0));raw+=packet
  dec=StreamDecoder();Path(cmd[cmd.index('--output')+1]).write_text(json.dumps(dict(version=5,status='VALID_COUNTER_PACKETS',raw_hex=raw.hex(),packets=dec.feed(raw))))
 b.tool=tool
 b.capture_packet('baseline');b.capture_packet('final')
 assert calls==['capture','nic','capture','nic']
 assert b.nic_before['rx_queue_1_packets']==2 and b.nic_after['rx_queue_1_packets']==4
 assert (Path(d)/'baseline-nic-attached.json').exists() and (Path(d)/'final-nic-attached.json').exists()
print('PASS NIC samples acquired only inside baseline/final attached snapshots, raw samples retained')
