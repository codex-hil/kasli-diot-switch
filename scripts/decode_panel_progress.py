"""Strict KD07/603-byte decoder; invalid publications never expose counters."""
from functools import reduce
from operator import xor
from decode_panel_tx_reject import decode as decode6
NAMES=('sampled_cycles','accepted_byte_cycles','blocked_valid_cycles','blocked_episodes','longest_blocked_run','link_down_edges','reset_rise_edges','inactive_cycles')
def decode(packet):
 if len(packet)!=603 or packet[:3]!=b'KD\x07':raise ValueError('Wrong KD07 length/version')
 if reduce(xor,packet,0):raise ValueError('Checksum mismatch')
 error=packet[5]&7;source=(packet[5]>>3)&7;valid=bool(packet[5]&128)
 if packet[4]&~7 or packet[5]&64 or error>4 or source>5 or (valid and (error or source)) or bool(error)!=bool(source):raise ValueError('Inconsistent KD07 flags')
 legacy=bytearray(b'KD\x06'+packet[3:6]+packet[6:22]+packet[34:410]);legacy[5]=error|(min(source,2)<<3)|(128 if valid else 0);legacy.append(reduce(xor,legacy,0))
 r=decode6(legacy);r.update(version=7,error_source=source)
 rows=[]
 for port in range(3):
  vals=[int.from_bytes(packet[410+port*64+n*8:418+port*64+n*8],'little') for n in range(8)]
  if valid:
   sampled,accepted,blocked,episodes,longest,down,resets,inactive=vals
   if accepted+blocked+inactive>sampled or episodes>blocked or longest>blocked or down>sampled or resets>sampled or (blocked==0 and (episodes or longest)) or (blocked>0 and (episodes==0 or longest==0)):raise ValueError('Inconsistent TX progress counters')
  rows.append(dict(port=port,generation=int.from_bytes(packet[22+4*port:26+4*port],'little'),counters=dict(zip(NAMES,vals)) if valid else None))
 r['tx_progress']=rows;return r
class StreamDecoder:
 def __init__(self):self.buffer=bytearray();self.bad_packets=0;self.skipped_bytes=0
 def feed(self,data):
  self.buffer.extend(data);out=[]
  while True:
   at=self.buffer.find(b'KD\x07')
   if at<0:
    count=max(0,len(self.buffer)-2);self.skipped_bytes+=count;del self.buffer[:count];break
   if at:self.skipped_bytes+=at;del self.buffer[:at]
   if len(self.buffer)<603:break
   try:r=decode(bytes(self.buffer[:603]))
   except ValueError:self.bad_packets+=1;self.skipped_bytes+=1;del self.buffer[0];continue
   out.append(r);del self.buffer[:603]
  return out
