#!/usr/bin/env python3
"""Compact tagged frames/CRC table for independent-clock full-core tests."""
from pathlib import Path
import zlib
def frame(src,seq):
 if src not in range(3) or seq not in range(256):raise ValueError('Fixture identity out of range')
 mac=lambda n:bytes([2,0,0,0,0,n+1])
 body=bytearray(mac((src+1)%3)+mac(src)+b'\x88\xb5'+bytes((k*17+src)&255 for k in range(1500)))
 body[14]=seq
 return bytes(body)+zlib.crc32(body).to_bytes(4,'little')
def generate():
 r=Path(__file__).resolve().parents[1]
 rows=['x"'+frame(src,0).hex().upper()+'"' for src in range(3)]
 crcs=['('+','.join('x"'+frame(src,seq)[-4:].hex().upper()+'"' for seq in range(256))+')' for src in range(3)]
 s=(r/'sim/switch_ingress_clock_template.vhd').read_text().replace('@FRAMES@',',\n'.join(rows)).replace('@CRCS@',',\n'.join(crcs))
 (r/'sim/switch_ingress_clock_tb.vhd').write_text(s)
if __name__=='__main__':generate()
