#!/usr/bin/env python3
from pathlib import Path
import zlib
r=Path(__file__).resolve().parents[1]
rows=[]
for seq in range(20):
 body=bytes.fromhex('02000000000102000000000288b5')+bytes([seq])+bytes((i*17+1)&255 for i in range(45))
 f=body+zlib.crc32(body).to_bytes(4,'little');assert len(f)==64
 rows.append('x"'+f.hex().upper()+'"')
const=' constant frames:frame_array(0 to 19):=(\n'+',\n'.join(rows)+');\n'
(r/'sim/flood_overload_tb.vhd').write_text((r/'sim/flood_overload_template.vhd').read_text().replace('@FRAMES@',const))
