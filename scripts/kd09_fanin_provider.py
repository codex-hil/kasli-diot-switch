"""Immutable KD09 admission; RX interval quality cannot excuse lost traffic."""
from functools import reduce
from operator import xor
from decode_panel_rx_spacing import decode
from kd08_fanin_provider import snapshot as snapshot8,diagnostics_delta as delta8
from panel_counter_window import validate
from rx_spacing_window import transport,clean,schema,ACCUM
from afxdp_fanin_contract import validated_rx_delta,snapshot_check

def legacy(packet):
 if not isinstance(packet,bytes):raise ValueError('Immutable raw KD09 packet required')
 decode(packet);b=bytearray(packet[:1058]);b[2]=8;b.append(reduce(xor,b,0));return bytes(b)
def snapshot(packet):
 r=decode(packet)
 if not schema([r]) or not all(b['valid'] for b in r['rx_spacing']):raise ValueError('Invalid KD09 RX bank in snapshot')
 result=snapshot8(legacy(packet));result['version']=9;result['rx_spacing']=r['rx_spacing'];return result
def window(packets):
 if not isinstance(packets,list) or len(packets)<2:raise ValueError('Two fresh raw packets required')
 decoded=[decode(p) for p in packets]
 if not validate(decoded,9) or not transport(decoded):raise ValueError('Invalid complete KD09 transport window')
 rows=[snapshot(p) for p in packets]
 for a,b in zip(rows,rows[1:]):validated_rx_delta(a,b);snapshot_check(a,b)
 return rows

def diagnostics_delta(before_raw,after_raw):
 a,b=decode(before_raw),decode(after_raw)
 if not transport([a,b]):raise ValueError('Unqualified KD09 transport interval')
 result=delta8(legacy(before_raw),legacy(after_raw));result['version']=9;rows=[]
 for x,y in zip(a['rx_spacing'],b['rx_spacing']):
  rows.append(dict(port=x['port'],generation_before=x['generation'],generation_after=y['generation'],before=x['values'],after=y['values'],counter_deltas={n:y['values'][n]-x['values'][n] for n in ACCUM},lifetime_minimum_decreased=y['values']['minimum_interval']<x['values']['minimum_interval']))
 result['rx_spacing']=rows;result['rx_spacing_window_clean']=clean([a,b])
 result['scope']+='; RX local-cycle shape-only intervals, lifetime minimum is not a trial minimum; clean can have zero new pairs and never replaces CRC/source/conservation checks'
 return result
