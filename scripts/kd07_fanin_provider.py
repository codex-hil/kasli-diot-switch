"""Pure immutable KD07 wire admission and TX progress evidence, no device I/O."""
from functools import reduce
from operator import xor
from decode_panel_progress import decode,NAMES
from kd06_fanin_provider import snapshot as snapshot6,diagnostics_delta as delta6
from panel_counter_window import validate
from afxdp_fanin_contract import validated_rx_delta,snapshot_check

def legacy(packet):
 if not isinstance(packet,bytes):raise ValueError('Immutable raw KD07 packet required')
 r=decode(packet)
 b=bytearray(b'KD\x06'+packet[3:6]+packet[6:22]+packet[34:410])
 b[5]=(r['error']|(min(r['error_source'],2)<<3)|(128 if r['valid'] else 0));b.append(reduce(xor,b,0))
 return bytes(b)
def snapshot(packet):
 r=decode(packet) if isinstance(packet,bytes) else None
 b=legacy(packet);result=snapshot6(b);result['version']=7
 result['tx_progress']=r['tx_progress'];return result
def window(packets):
 if not isinstance(packets,list) or len(packets)<2:raise ValueError('Two fresh raw packets required')
 records=[snapshot(p) for p in packets]
 if not validate([decode(p) for p in packets],7):raise ValueError('Invalid complete KD07 window')
 for a,b in zip(records,records[1:]):validated_rx_delta(a,b);snapshot_check(a,b)
 return records
def diagnostics_delta(before_raw,after_raw):
 a,b=snapshot(before_raw),snapshot(after_raw)
 result=delta6(legacy(before_raw),legacy(after_raw));result['version']=7;rows=[]
 for x,y in zip(a['tx_progress'],b['tx_progress']):
  if not 0<((y['generation']-x['generation'])&0xffffffff)<2**31:raise ValueError('Stale progress generation')
  delta={n:y['counters'][n]-x['counters'][n] for n in NAMES}
  if any(v<0 for v in delta.values()) or delta['sampled_cycles']<=0:raise ValueError('TX progress reset/wrap/stale')
  if delta['accepted_byte_cycles']+delta['blocked_valid_cycles']+delta['inactive_cycles']>delta['sampled_cycles']:raise ValueError('TX progress interval conservation mismatch')
  # Global maximum is retained as an absolute history value, never a count or
  # measured trial maximum when it has not increased in the interval.
  delta.pop('longest_blocked_run')
  rows.append(dict(port=x['port'],generation_before=x['generation'],generation_after=y['generation'],before=x['counters'],after=y['counters'],counter_deltas=delta,max_history_increased=y['counters']['longest_blocked_run']>x['counters']['longest_blocked_run']))
 result['tx_progress']=rows;result['scope']+='; progress values sampled sequentially per port; global longest run is not necessarily the trial maximum; PCS reset counter records restart requests only'
 return result
