"""Explicit synthetic raw UART fixtures. Never a hardware/source-admission result."""
from functools import reduce
from operator import xor
from decode_panel_rx_spacing import StreamDecoder
from rx_spacing_window import clean

def capture(seq,gen,count,bank=2,trace_parts=None):
 raw=b''
 for offset in range(2):
  g=gen+offset
  b=bytearray(b'KD\x06'+bytes([(seq+offset)%256,7,128]));b+=g.to_bytes(4,'little')*4
  for p in range(3):b+=(count if p==bank else 0).to_bytes(8,'little')+bytes(64)
  b+=bytes(160)
  b=bytearray(b'KD\x07'+b[3:22])+g.to_bytes(4,'little')*3+b[22:]
  for _ in range(3):b+=b''.join(v.to_bytes(8,'little') for v in (100000+g*1000,10,1,1,1,0,0,0))
  b[2]=9
  b+=(trace_parts[offset] if trace_parts is not None else bytes([0,5,0,0,0,0,0,0])+bytes(448))
  for p in range(3):
   n=count if p==bank else 0
   # Source proof uses60Bframes: rawEOF/nonmatching invalidations, no1526Bmatches.
   words=(n,0,0,0,0,0,0,0,n,(1<<64)-1,0,0)
   b+=bytes([128,0,0,0])+g.to_bytes(4,'little')+b''.join(v.to_bytes(8,'little') for v in words)
  b.append(reduce(xor,b,0));raw+=b
 d=StreamDecoder();packets=d.feed(raw)
 return dict(version=9,status='VALID_COUNTER_PACKETS',raw_hex=raw.hex(),packets=packets,native_counter_window_valid=True,rx_spacing_transport_valid=True,rx_spacing_window_clean=clean(packets),sequence_gaps=0,generations_advance=True,scope='SYNTHETIC TEST MODEL, NOT HARDWARE EVIDENCE')
