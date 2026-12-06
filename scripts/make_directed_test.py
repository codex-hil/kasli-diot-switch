#!/usr/bin/env python3
from pathlib import Path
import zlib
root=Path(__file__).resolve().parents[1]
mac_a=bytes.fromhex('020000000001');mac_b=bytes.fromhex('020000000002')
def frame(dst,src,n=60,bad=False):
 body=dst+src+b'\x88\xb5'+bytes((i*17+3)&255 for i in range(n-14))
 f=body+zlib.crc32(body).to_bytes(4,'little')
 return f[:-1]+bytes([f[-1]^1]) if bad else f
frames=[frame(mac_b,mac_a),frame(mac_a,mac_b),frame(bytes.fromhex('020000000099'),mac_a),
 frame(bytes.fromhex('01005e000001'),mac_a),frame(b'\xff'*6,mac_a),frame(b'\xff'*6,mac_a,bad=True),
 frame(mac_b,mac_a,1514),frame(bytes.fromhex('0180c2000001'),mac_a)]
constants='\n'.join(f' constant F{i}:bytes_t(0 to {len(f)-1}):=('+','.join(f'x"{b:02X}"' for b in f)+');' for i,f in enumerate(frames))
case='\n'.join(f' when {i}=>return F{i}(idx);' for i in range(len(frames)))
length='\n'.join(f' when {i}=>return {len(f)};' for i,f in enumerate(frames))
template=(root/'sim/switch_directed_template.vhd').read_text()
(root/'sim/switch_directed_tb.vhd').write_text(template.replace('@CONSTANTS@',constants).replace('@CASES@',case).replace('@LENGTHS@',length))
