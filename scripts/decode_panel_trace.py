"""KD08/1059B: unchanged KD07 counter body plus independently valid8-row chunk."""
from functools import reduce
from operator import xor
from decode_panel_progress import decode as decode7
from decode_fifo_trace import decode as decode_row
LENGTH=1059
def decode(packet):
 if len(packet)!=LENGTH or packet[:3]!=b'KD\x08':raise ValueError('Wrong KD08 length/version')
 if reduce(xor,packet,0):raise ValueError('Checksum mismatch')
 old=bytearray(packet[:602]);old[2]=7;old.append(reduce(xor,old,0));result=decode7(old);result['version']=8
 port,flags,first,used,total,following=packet[602:608]
 valid=bool(flags&128);error=flags&7
 if port>2 or flags&120 or error>5 or first>63 or used>8 or total>64 or following>63 or packet[608:610]!=b'\x00\x00' or (valid and error):raise ValueError('Invalid trace chunk header')
 rows=[]
 if valid:
  if not used or not total or first+used>total or following!=(0 if first+used==total else first+used):raise ValueError('Incoherent trace chunk extent')
  for i in range(used):
   raw=packet[610+56*i:666+56*i];row=decode_row([int.from_bytes(raw[4*j:4*j+4],'little') for j in range(14)])
   if row['index']!=first+i or row['count']!=total:raise ValueError('Chunk row index/count mismatch')
   if rows and any(row[k]!=rows[0][k] for k in ('session','cursor','wrapped')):raise ValueError('Mixed trace chunk epochs')
   rows.append(row)
  if len({r['transaction'] for r in rows})!=used or len({r['generation'] for r in rows})!=used:raise ValueError('Repeated chunk transaction')
  if any(packet[610+56*used:1058]):raise ValueError('Nonzero unused row padding')
 result['trace']=dict(port=port,valid=valid,error=error,first=first,used=used,total=total,next_index=following,rows=rows if valid else None)
 return result

class StreamDecoder:
 def __init__(self):self.buffer=bytearray();self.bad_packets=0;self.skipped_bytes=0
 def feed(self,data):
  self.buffer.extend(data);out=[]
  while True:
   at=self.buffer.find(b'KD\x08')
   if at<0:
    count=max(0,len(self.buffer)-2);self.skipped_bytes+=count;del self.buffer[:count];break
   if at:self.skipped_bytes+=at;del self.buffer[:at]
   if len(self.buffer)<1059:break
   try:r=decode(bytes(self.buffer[:1059]))
   except ValueError:self.bad_packets+=1;self.skipped_bytes+=1;del self.buffer[0];continue
   out.append(r);del self.buffer[:1059]
  return out
