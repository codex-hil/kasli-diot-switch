#!/usr/bin/env python3
"""Render a separate bounded unicast/broadcast asynchronous-clock test."""
from pathlib import Path
import zlib
from make_ingress_clock_test import frame

def background(seq):
 if seq not in range(6):raise ValueError('Background identity out of range')
 body=bytearray(b'\xff'*6+b'\x02\x00\x00\x00\x00\x01'+b'\x88\xb6'+bytes((k*19+3)&255 for k in range(46)))
 body[14]=seq
 return bytes(body)+zlib.crc32(body).to_bytes(4,'little')

def generate():
 r=Path(__file__).resolve().parents[1]
 rows=['x"'+frame(src,0).hex().upper()+'"' for src in range(3)]
 crcs=['('+','.join('x"'+frame(src,seq)[-4:].hex().upper()+'"' for seq in range(256))+')' for src in range(3)]
 bg=['x"'+background(seq).hex().upper()+'"' for seq in range(6)]
 s=(r/'sim/switch_ingress_background_template.vhd').read_text().replace('@FRAMES@',',\n'.join(rows)).replace('@CRCS@',',\n'.join(crcs)).replace('@BACKGROUND@',',\n'.join(bg))
 (r/'sim/switch_ingress_background_tb.vhd').write_text(s)
if __name__=='__main__':generate()
