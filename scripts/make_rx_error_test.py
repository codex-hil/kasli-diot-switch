#!/usr/bin/env python3
"""Independent zlib FCS vectors for PHY-error packet rejection/recovery."""
from pathlib import Path
import zlib
r=Path(__file__).resolve().parents[1]
frames=[]
for seq in range(32):
 source=bytes.fromhex('020000000080' if seq%3==1 else ('020000000002' if seq%3==0 and seq else '020000000001'))
 destination=bytes.fromhex('020000000080') if seq%3==0 and seq else b'\xff'*6
 body=destination+source+b'\x88\xb5'+bytes([seq])+bytes((seq*7+i*17)&255 for i in range(45))
 frames.append(body+zlib.crc32(body).to_bytes(4,'little'))
constants='\n'.join(' constant F%d:bytes_t(0 to 63):=(%s);'%(i,','.join('x"%02X"'%b for b in f)) for i,f in enumerate(frames))
cases='\n'.join(' when %d=>return F%d(idx);'%(i,i) for i in range(len(frames)))
s=(r/'sim/switch_rx_error_template.vhd').read_text().replace('@CONSTANTS@',constants).replace('@CASES@',cases)
(r/'sim/switch_rx_error_tb.vhd').write_text(s)
