#!/usr/bin/env python3
"""Generate a bounded panel3 regression: 1514-byte payload+headers plus FCS.
Reuse the sustained traffic/congestion scoreboard, with a compact 32-frame
fixture cycle. This is not an asynchronous PHY or hardware timing model.
"""
from pathlib import Path
import argparse,zlib
args=argparse.ArgumentParser();args.add_argument("--minimum",action="store_true");a=args.parse_args()
r=Path(__file__).resolve().parents[1]
s=(r/'sim/switch_traffic_template.vhd').read_text()
s=s.replace('switch_traffic_tb','switch_panel_large_tb')
s=s.replace('P=11','P=3').replace('assert P=2 or P=4 or P=8 or P=3 or P=12','assert P=3')
s=s.replace('511 downto 0','12143 downto 0').replace('511-8*idx downto 504-8*idx','12143-8*idx downto 12136-8*idx')
s=s.replace('6144+src*256+seq','192+src*32+(seq mod 32)').replace('mode*3072+src*256+seq','mode*96+src*32+(seq mod 32)')
s=s.replace('0 to 63','0 to 1517').replace('idx(i)<72','idx(i)<1526').replace('idx(i)=72','idx(i)=1526').replace('0 to 71','0 to 1525').replace('0 to 63 loop assert packet','0 to 1517 loop assert packet')
s=s.replace('*84','*1538').replace('min-size frames per physical port,84-cycle','1514-byte frames per physical port,1538-cycle')
# Allow full large-frame queues to drain after stimuli and output stalls.
s=s.replace('0 to 2499','0 to 19999').replace('0 to 5999','0 to 59999').replace('0 to 399','0 to 19999')
rows=[]
for mode in range(3):
 for source in range(3):
  for seq in range(32):
   mac=lambda n:bytes([2,0,0,0,0,n+1])
   destination=(source+1)%3 if mode==2 else (source^1 if mode==0 else 0)
   body=mac(destination)+mac(source)+b'\x88\xb5'+bytes([seq])+bytes((i*17+source)&255 for i in range(1499))
   assert len(body)==1514
   frame=body+zlib.crc32(body).to_bytes(4,'little')
   rows.append('x"'+frame.hex().upper()+'"')
s=s.replace('@FRAMES@',' constant frames:frame_array(0 to 287):=(\n'+',\n'.join(rows)+');\n')
if a.minimum:
 # Preserve the large fixture exactly by default; this variant uses the same
 # ring/scoreboard but fresh minimum-frame contents and short drain windows.
 s=(r/'sim/switch_traffic_template.vhd').read_text()
 s=s.replace('switch_traffic_tb','switch_panel_min_tb').replace('P=11','P=3')
 s=s.replace('assert P=2 or P=4 or P=8 or P=3 or P=12','assert P=3')
 s=s.replace('6144+src*256+seq','192+src*32+(seq mod 32)').replace('mode*3072+src*256+seq','mode*96+src*32+(seq mod 32)')
 rows=[]
 for mode in range(3):
  for source in range(3):
   for seq in range(32):
    destination=(source+1)%3 if mode==2 else (source^1 if mode==0 else 0)
    body=mac(destination)+mac(source)+b'\x88\xb5'+bytes([seq])+bytes((i*17+source)&255 for i in range(45))
    assert len(body)==60
    rows.append('x"'+(body+zlib.crc32(body).to_bytes(4,'little')).hex().upper()+'"')
 s=s.replace('@FRAMES@',' constant frames:frame_array(0 to 287):=(\n'+',\n'.join(rows)+');\n')
 (r/'sim/switch_panel_min_tb.vhd').write_text(s)
else:
 (r/'sim/switch_panel_large_tb.vhd').write_text(s)
