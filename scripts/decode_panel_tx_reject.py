#!/usr/bin/env python3
"""KD06/399B: RX9x3, TX16 event totals plus4 low-queue first-data-fault words."""
from functools import reduce
from operator import xor
from decode_panel_rx_tx import decode as decode5
from decode_first_fault import decode_first_fault

def decode(packet):
    if len(packet)!=399 or packet[:3]!=b'KD\x06':raise ValueError('Wrong KD06 length/version')
    if reduce(xor,packet,0):raise ValueError('Checksum mismatch')
    legacy=bytearray(b'KD\x05'+packet[3:270]);legacy.append(reduce(xor,legacy,0))
    result=decode5(legacy);result['version']=6
    valid=result['valid'];causes=[];faults=[]
    for port in range(4):
        row={name:int.from_bytes(packet[238+8*(4+3*port+i):246+8*(4+3*port+i)],'little') for i,name in enumerate(('data_only','metadata_only','both'))} if valid else None
        if valid and sum(row.values())%(1<<64)!=result['tx_overflow'][port]:raise ValueError('TX cause conservation mismatch')
        causes.append(row)
        faults.append(int.from_bytes(packet[366+port*8:374+port*8],'little') if valid else None)
    result['tx_reject_counters']=causes;result['tx_first_fault_raw']=faults
    result['tx_first_fault']=[decode_first_fault(v) if valid else None for v in faults]
    return result

class StreamDecoder:
    """Bounded resynchronization across arbitrary USB/UART read boundaries."""
    def __init__(self):
        self.buffer=bytearray();self.bad_packets=0;self.skipped_bytes=0
    def feed(self,data):
        self.buffer.extend(data);out=[]
        while True:
            start=self.buffer.find(b'KD\x06')
            if start<0:
                discard=max(0,len(self.buffer)-2);self.skipped_bytes+=discard
                del self.buffer[:discard];break
            if start:self.skipped_bytes+=start;del self.buffer[:start]
            if len(self.buffer)<399:break
            try:decoded=decode(bytes(self.buffer[:399]))
            except ValueError:
                self.bad_packets+=1;self.skipped_bytes+=1;del self.buffer[0];continue
            out.append(decoded);del self.buffer[:399]
        return out
