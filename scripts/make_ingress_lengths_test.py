#!/usr/bin/env python3
"""Render bounded 64/65/512/1518-byte ingress traffic, CRC included."""
from pathlib import Path
import zlib
from make_ingress_clock_test import frame
from make_ingress_background_test import background
LENGTHS=(64,65,512,1518)
def mixed_frame(src,seq):
 if src not in range(3) or seq not in range(256):raise ValueError('Identity out of range')
 body=frame(src,seq)[:LENGTHS[(src+seq)%4]-4]
 return body+zlib.crc32(body).to_bytes(4,'little')
def generate():
 r=Path(__file__).resolve().parents[1]
 rows=['x"'+frame(src,0).hex().upper()+'"' for src in range(3)]
 crcs=['('+','.join('x"'+mixed_frame(src,seq)[-4:].hex().upper()+'"' for seq in range(256))+')' for src in range(3)]
 bg=['x"'+background(seq).hex().upper()+'"' for seq in range(6)]
 s=(r/'sim/switch_ingress_lengths_template.vhd').read_text().replace('@FRAMES@',',\n'.join(rows)).replace('@CRCS@',',\n'.join(crcs)).replace('@BACKGROUND@',',\n'.join(bg))
 (r/'sim/switch_ingress_lengths_tb.vhd').write_text(s)
if __name__=='__main__':generate()
