#!/usr/bin/env python3
from panel_frame_test import frame,score
f=frame(b'\xff'*6,bytes.fromhex('020000000001'),bytes(16),7,60)
assert len(f)==60
assert not score(f,{1,2},{1:[f],2:[f]})
for bad in [{1:[f]}, {0:[f],1:[f],2:[f]}, {1:[f,f],2:[f]}, {1:[f[:-1]+b'X'],2:[f]}]:
 assert score(f,{1,2},bad)
for n in [60,512,1514]:assert len(frame(bytes(6),bytes(6),bytes(16),1,n))==n
print('PASS scorer rejects loss, wrong-port delivery, duplicates and byte corruption')
