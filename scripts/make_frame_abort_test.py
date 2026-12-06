#!/usr/bin/env python3
"""Golden zlib frames for frame-checker abort/CRC/word-width regression."""
from pathlib import Path
import zlib
r=Path(__file__).resolve().parents[1]
frames=[]
for n in range(12):
 size=1518 if n in [7,8,9] else 64
 body=b'\xff'*6+bytes.fromhex('020000000001')+b'\x88\xb5'+bytes((i*17+n*7)&255 for i in range(size-18))
 f=body+zlib.crc32(body).to_bytes(4,'little')
 if n==6:f=f[:-1]+bytes([f[-1]^1])
 frames.append(f)
constants='\n'.join('constant F%d:bytes_t(0 to %d):=(%s);'%(i,len(f)-1,','.join('x"%02X"'%x for x in f)) for i,f in enumerate(frames))
cases='\n'.join('when %d=>return F%d(idx);'%(i,i) for i in range(len(frames)))
s=(r/'sim/frame_abort_template.vhd').read_text().replace('@CONSTANTS@',constants).replace('@CASES@',cases)
(r/'sim/frame_abort_tb.vhd').write_text(s)
