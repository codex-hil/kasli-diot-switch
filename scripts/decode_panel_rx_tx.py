#!/usr/bin/env python3
"""Strict KD05 decoder, no hardware values inferred when valid is false."""
from functools import reduce
from operator import xor
from decode_panel_first_fault import decode as decode_rx

def decode(packet):
    if len(packet)!=271 or packet[:3]!=b'KD\x05':raise ValueError('Wrong KD05 length/version')
    if reduce(xor,packet,0):raise ValueError('Checksum mismatch')
    if packet[4]&~7 or packet[5]&0x60:raise ValueError('Reserved flags')
    error=packet[5]&7;source=(packet[5]>>3)&3;valid=bool(packet[5]&128)
    if error>4 or source==3 or (valid and (error or source)) or bool(error)!=bool(source):raise ValueError('Inconsistent acquisition flags')
    # Reuse unchanged, strict KD04 field decoder for the RX portion.
    rx=bytearray(b'KD\x04'+packet[3:6]+packet[6:18]+packet[22:238])
    rx[5]=error | (128 if valid else 0)
    rx.append(reduce(xor,rx,0));result=decode_rx(rx)
    result.update(version=5,error_source=source,tx_generation=int.from_bytes(packet[18:22],'little'),
        tx_overflow=[int.from_bytes(packet[238+8*p:246+8*p],'little') for p in range(4)] if valid else None)
    return result

class StreamDecoder:
    """Bounded resynchronization across arbitrary USB/UART read boundaries."""
    def __init__(self):
        self.buffer=bytearray();self.bad_packets=0;self.skipped_bytes=0
    def feed(self,data):
        self.buffer.extend(data);out=[]
        while True:
            start=self.buffer.find(b'KD\x05')
            if start<0:
                discard=max(0,len(self.buffer)-2);self.skipped_bytes+=discard
                del self.buffer[:discard];break
            if start:self.skipped_bytes+=start;del self.buffer[:start]
            if len(self.buffer)<271:break
            try:decoded=decode(bytes(self.buffer[:271]))
            except ValueError:
                self.bad_packets+=1;self.skipped_bytes+=1;del self.buffer[0];continue
            out.append(decoded);del self.buffer[:271]
        return out
