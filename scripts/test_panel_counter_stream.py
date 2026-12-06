from functools import reduce
from operator import xor
from decode_panel_counters import StreamDecoder as Stream2,decode as decode2
from decode_panel_reject_counters import StreamDecoder as Stream3,decode as decode3
from decode_panel_first_fault import StreamDecoder as Stream4,decode as decode4

def packet(seq,version):
    size={2:139,3:211,4:235}[version]
    p=bytearray(b'KD'+bytes([version,seq,7,128])+bytes(size-7));p.append(reduce(xor,p,0));assert len(p)==size;return p
for version,cls,decode in ((2,Stream2,decode2),(3,Stream3,decode3),(4,Stream4,decode4)):
    size={2:139,3:211,4:235}[version]
    bad=packet(8,version);bad[50]^=1
    wire=b'junkKD\x01old'+packet(6,3 if version==2 else 2)+packet(9,version)+bad+packet(10,version)+packet(11,version)
    for chunk in [1,2,7,64,size,512]:
        d=cls();out=[]
        for i in range(0,len(wire),chunk):out+=d.feed(wire[i:i+chunk])
        assert [x['sequence'] for x in out]==[9,10,11]
        assert d.bad_packets==1 and len(d.buffer)<=2
    try:decode(packet(1,3 if version==2 else 2))
    except ValueError:pass
    else:raise AssertionError('Wrong version accepted')
    print('PASS streaming UART version',version,'six chunk sizes, other-version rejection, corruption and partial headers')
