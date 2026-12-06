"""Strict KD09 decoder. Transport valid is independent of clean measurement windows."""
from functools import reduce
from operator import xor
from decode_panel_trace import decode as decode8
LENGTH=1371
NAMES=('raw_eofs','matching_eofs','pairs','below_2000','below_3125','below_5000',
       'below_6250','error_frames','invalidations','minimum_interval','timer_expiries','flags')


def decode(packet):
    if len(packet)!=LENGTH or packet[:3]!=b'KD\x09':
        raise ValueError('Wrong KD09 length/version')
    if reduce(xor,packet,0): raise ValueError('Checksum mismatch')
    body=bytearray(packet[:1058]);body[2]=8;body.append(reduce(xor,body,0))
    result=decode8(body);result['version']=9
    banks=[]
    for p in range(3):
        raw=packet[1058+104*p:1058+104*(p+1)]
        flags=raw[0];valid=bool(flags&128);error=flags&7
        if flags&120 or error>4 or (valid and error) or any(raw[1:4]):
            raise ValueError('Invalid spacing bank header')
        gen=int.from_bytes(raw[4:8],'little')
        if not valid and any(raw[4:]): raise ValueError('Nonzero invalid spacing bank')
        words=[int.from_bytes(raw[8+8*i:16+8*i],'little') for i in range(12)]
        if valid and words[11]&~15: raise ValueError('Reserved spacing monitor flags')
        values=dict(zip(NAMES,words)) if valid else None
        banks.append(dict(port=p,valid=valid,error=error,generation=gen,values=values))
    result['rx_spacing']=banks
    return result


class StreamDecoder:
    def __init__(self): self.buffer=bytearray();self.bad_packets=0;self.skipped_bytes=0
    def feed(self,data):
        self.buffer.extend(data);out=[]
        while True:
            at=self.buffer.find(b'KD\x09')
            if at<0:
                n=max(0,len(self.buffer)-2);self.skipped_bytes+=n;del self.buffer[:n];break
            if at: self.skipped_bytes+=at;del self.buffer[:at]
            if len(self.buffer)<LENGTH: break
            try: item=decode(bytes(self.buffer[:LENGTH]))
            except ValueError:
                self.bad_packets+=1;self.skipped_bytes+=1;del self.buffer[0];continue
            out.append(item);del self.buffer[:LENGTH]
        return out
