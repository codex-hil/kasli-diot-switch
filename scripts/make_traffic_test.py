#!/usr/bin/env python3
from pathlib import Path
import zlib
r=Path(__file__).resolve().parents[1]
rows=[]
for mode in range(3):
 for source in range(12):
  for seq in range(256):
   mac=lambda n:bytes([2,0,0,0,0,n+1])
   destination = source^1 if mode==0 else ((source+1)%11 if mode==2 else 0)
   body=mac(destination)+mac(source)+b'\x88\xb5'+bytes([seq])+bytes((i*17+source)&255 for i in range(45))
   frame=body+zlib.crc32(body).to_bytes(4,'little');assert len(frame)==64
   rows.append('x"'+frame.hex().upper()+'"')
constants=' constant frames:frame_array(0 to 9215):=(\n'+',\n'.join(rows)+');\n'
s=(r/'sim/switch_traffic_template.vhd').read_text().replace('@FRAMES@',constants)
(r/'sim/switch_traffic_tb.vhd').write_text(s)
