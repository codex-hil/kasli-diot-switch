"""Immutable KD08 counter admission; trace validity is independent of counters."""
from functools import reduce
from operator import xor
from decode_panel_trace import decode
from kd07_fanin_provider import snapshot as snapshot7,diagnostics_delta as delta7
from panel_counter_window import validate
from afxdp_fanin_contract import validated_rx_delta,snapshot_check

def legacy(packet):
 if not isinstance(packet,bytes):raise ValueError('Immutable raw KD08 packet required')
 decode(packet)
 b=bytearray(packet[:602]);b[2]=7;b.append(reduce(xor,b,0));return bytes(b)
def snapshot(packet):
 r=decode(packet);result=snapshot7(legacy(packet));result['version']=8;result['trace']=r['trace'];return result
def window(packets):
 if not isinstance(packets,list) or len(packets)<2:raise ValueError('Two fresh raw packets required')
 records=[snapshot(p) for p in packets]
 if not validate([decode(p) for p in packets],8):raise ValueError('Invalid complete KD08 window')
 for a,b in zip(records,records[1:]):validated_rx_delta(a,b);snapshot_check(a,b)
 return records
def diagnostics_delta(before_raw,after_raw):
 r=delta7(legacy(before_raw),legacy(after_raw));r['version']=8
 r['trace_before']=decode(before_raw)['trace'];r['trace_after']=decode(after_raw)['trace']
 r['scope']+='; trace chunks independently valid, incomplete chunks do not establish full history'
 return r
