"""Independent Python Ethernet vectors; no packet sockets or hardware access."""
import binascii
from pathlib import Path

def frame(port,run,sequence,size,destination,bad_crc=False):
 if any(type(x) is not int for x in (port,run,sequence,size)) or not 0<=port<=10 or not 0<run<2**32 or not 0<sequence<=1000000 or size not in (60,512,1514) or not isinstance(destination,bytes) or len(destination)!=6 or not any(destination):
  raise ValueError('Closed virtual frame fields required')
 payload=bytearray(destination+bytes([2,0x56,0x50,0,0,port])+b'\x88\xb5KD11'+bytes([1,port])+run.to_bytes(4,'big')+sequence.to_bytes(4,'big')+size.to_bytes(2,'big'))
 for i in range(30,size):payload.append((i*17+port*31+(run&255)+(sequence&255))&255)
 fcs=bytearray(binascii.crc32(payload).to_bytes(4,'little'))
 if bad_crc:fcs[0]^=1
 return b'\x55'*7+b'\xd5'+payload+fcs

def write(path):
 cases=[(60,3,84,17,0),(512,2,700,19,0),(1514,2,1600,21,0),(60,3,95,23,2)]
 with Path(path).open('w') as f:
  for size,count,period,run,bad in cases:
   f.write(f'{size} {count} {period} {run} {bad}\n')
   for sequence in range(1,count+1):f.write(frame(4,run,sequence,size,bytes.fromhex('020000000088'),sequence==bad).hex(' ')+'\n')
if __name__=='__main__':
 import sys
 write(sys.argv[1])
