#!/usr/bin/env python3
"""Decode a validated version4 UART packet; never infer validity from data."""
from functools import reduce
from operator import xor
from decode_first_fault import decode_first_fault

def decode(packet):
    if len(packet)!=235 or packet[:3]!=b'KD\x04':raise ValueError('Wrong packet length/version')
    if reduce(xor,packet,0):raise ValueError('Checksum mismatch')
    if packet[4]&~7 or packet[5]&0x78:raise ValueError('Reserved flags set')
    error=packet[5]&7;valid=bool(packet[5]&128)
    if valid and error:raise ValueError('Valid data with acquisition error')
    names=['checked_eof','phy_error_cause','crc_error_cause','final_revert','fifo_overflow','reject_data_only','reject_metadata_only','reject_both']
    generations=[int.from_bytes(packet[6+i*4:10+i*4],'little') for i in range(3)]
    banks=[]
    for port in range(3):
        base=18+72*port
        banks.append({'port':port,'generation':generations[port],
          'counters':{n:int.from_bytes(packet[base+i*8:base+(i+1)*8],'little') for i,n in enumerate(names)} if valid else None,
          'first_fault_raw':int.from_bytes(packet[base+64:base+72],'little') if valid else None,
          'first_fault':decode_first_fault(int.from_bytes(packet[base+64:base+72],'little')) if valid else None})
    return {'version':4,'sequence':packet[3],'link_mask':packet[4],'valid':valid,'error':error,'banks':banks}

class StreamDecoder:
    """Bounded resynchronization across arbitrary USB/UART read boundaries."""
    def __init__(self):
        self.buffer=bytearray();self.bad_packets=0;self.skipped_bytes=0
    def feed(self,data):
        self.buffer.extend(data);out=[]
        while True:
            start=self.buffer.find(b'KD\x04')
            if start<0:
                discard=max(0,len(self.buffer)-2);self.skipped_bytes+=discard
                del self.buffer[:discard];break
            if start:self.skipped_bytes+=start;del self.buffer[:start]
            if len(self.buffer)<235:break
            try:decoded=decode(bytes(self.buffer[:235]))
            except ValueError:
                self.bad_packets+=1;self.skipped_bytes+=1;del self.buffer[0];continue
            out.append(decoded);del self.buffer[:235]
        return out
