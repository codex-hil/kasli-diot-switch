"""Independent frame mutations and expected analyzer counters; no hardware."""
import binascii
from pathlib import Path
from virtual_traffic_vectors import frame
DST=bytes.fromhex('025650000003')
def corrected(data):return data[:-4]+binascii.crc32(data[8:-4]).to_bytes(4,'little')
def write(path):
 cases=[]
 def add(name,size,count,frames,good,bad=0,crc=0,length=0,content=0,dups=0,reorder=0,gaps=0,foreign=0,complete=0):
  cases.append((name,size,count,frames,[len(frames),good,bad,foreign,crc,length,content,dups,reorder,gaps,complete]))
 for size in (60,512,1514):add('clean'+str(size),size,3,[frame(4,31,s,size,DST) for s in (1,2,3)],3,complete=1)
 clean=lambda s:frame(4,31,s,60,DST)
 add('badcrc',60,3,[clean(1),frame(4,31,2,60,DST,True),clean(3)],2,bad=1,crc=1,gaps=1)
 add('duplicate',60,3,[clean(1),clean(1),clean(2),clean(3)],3,bad=1,dups=1)
 add('reordered',60,3,[clean(1),clean(3),clean(2)],2,bad=1,reorder=1,gaps=1)
 add('missing_tail',60,3,[clean(1),clean(2)],2)
 add('gap',60,3,[clean(1),clean(3)],2,gaps=1)
 data=bytearray(clean(1));data[48]^=1;data=corrected(bytes(data));add('payload',60,1,[data],0,bad=1,content=1)
 data=clean(1)[:-1];add('truncated',60,1,[data],0,bad=1,crc=1,length=1)
 data=bytearray(clean(1));data[0]^=1;add('preamble',60,1,[bytes(data)],0,bad=1,content=1)
 add('wrongrun',60,1,[frame(4,32,1,60,DST)],0,bad=1,content=1)
 add('wrongsource',60,1,[frame(5,31,1,60,DST)],0,bad=1,content=1)
 data=bytearray(clean(1));data[19]=255;data[27]=255;data=corrected(bytes(data));add('out_of_range_source255',60,1,[data],0,bad=1,content=1)
 add('wrongdest',60,1,[frame(4,31,1,60,bytes.fromhex('025650000002'))],0,bad=1,content=1)
 data=bytearray(clean(1));data[20:26]=b'OTHER!';data=corrected(bytes(data));add('foreign',60,1,[data],0,foreign=1)
 with Path(path).open('w') as f:
  for name,size,count,frames,expected in cases:
   f.write(' '.join(map(str,[size,count,len(frames),*expected]))+'\n')
   for data in frames:f.write(str(len(data))+' '+data.hex(' ')+'\n')
 return [x[0] for x in cases]
if __name__=='__main__':
 import sys,json
 print(json.dumps(write(sys.argv[1])))
