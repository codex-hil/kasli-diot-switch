#!/usr/bin/env python3
"""Generate only CRC constants for a compact full-switch multi-input test."""
from pathlib import Path
import zlib
r=Path(__file__).resolve().parents[1]
rows=[]
for src in range(3):
 for seq in range(16):
  size=168 if seq%4==1 else 1514
  dst=(src+1)%3
  body=bytes([2,0,0,0,0,dst+1,2,0,0,0,0,src+1,0x88,0xb5,seq])+bytes((src*61+seq*17+b)%256 for b in range(15,size))
  rows.append('x"'+zlib.crc32(body).to_bytes(4,'little').hex().upper()+'"')
s=(r/'sim/switch_mixed_ingress_template.vhd').read_text().replace('@FCS@',',\n'.join(rows))
(r/'sim/switch_mixed_ingress_tb.vhd').write_text(s)
