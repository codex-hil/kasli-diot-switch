"""Pure KD06 fan-in snapshots; preserves low-queue cause and first-fault evidence.

No I/O or live admission. CPU must remain idle. A nonzero physical TX first fault
is evidence, not an admission failure: it can predate the current capture.
"""
from functools import reduce
from operator import xor
from decode_panel_tx_reject import decode
from kd05_fanin_provider import snapshot as snapshot5
from panel_counter_window import validate
from afxdp_fanin_contract import snapshot_check,validated_rx_delta
CAUSES=('data_only','metadata_only','both')

def snapshot(packet):
 if not isinstance(packet,bytes):raise ValueError('Raw immutable KD06 packet required')
 r=decode(packet)
 # Reuse unchanged healthy RX and lifetime TX admission through an exact KD05
 # representation. Extended diagnostics are validated by the KD06 decoder first.
 legacy=bytearray(b'KD\x05'+packet[3:270]);legacy.append(reduce(xor,legacy,0))
 result=snapshot5(bytes(legacy));result['version']=6
 if any(r['tx_reject_counters'][3].values()) or r['tx_first_fault_raw'][3]:raise ValueError('Disabled CPU has reject/first-fault history')
 result['tx_reject_counters']=r['tx_reject_counters']
 result['tx_first_fault_raw']=r['tx_first_fault_raw']
 result['tx_first_fault']=r['tx_first_fault']
 return result

def window(packets):
 if not isinstance(packets,list) or len(packets)<2:raise ValueError('Two fresh raw packets required')
 records=[snapshot(p) for p in packets]
 if not validate([decode(p) for p in packets],6):raise ValueError('Invalid KD06 complete window')
 for a,b in zip(records,records[1:]):validated_rx_delta(a,b);snapshot_check(a,b)
 return records

def diagnostics_delta(before_raw,after_raw):
 """Counter deltas plus metadata epoch observations; never assigns old faults."""
 a,b=snapshot(before_raw),snapshot(after_raw)
 rx=validated_rx_delta(a,b);tx=snapshot_check(a,b);rows=[]
 if not 0<((b['sequence']-a['sequence'])&255)<128:raise ValueError('Stale/gapped-order diagnostics endpoints')
 for port in range(4):
  causes={n:b['tx_reject_counters'][port][n]-a['tx_reject_counters'][port][n] for n in CAUSES}
  if any(v<0 for v in causes.values()):raise ValueError('TX cause reset/wrap')
  if sum(causes.values())!=(tx[port] if port<3 else 0):raise ValueError('TX delta cause mismatch')
  old,new=a['tx_first_fault_raw'][port],b['tx_first_fault_raw'][port]
  epoch='empty' if old==new==0 else 'preexisting' if old==new else 'newly_observed' if old==0 else 'cleared_or_replaced'
  rows.append(dict(port=port,causes=causes,first_fault_before=old,first_fault_after=new,first_fault_decoded=b['tx_first_fault'][port],metadata_epoch=epoch))
 return dict(version=6,rx_frames=rx,tx_overflow=tx,ports=rows,scope='Lifetime counter differences; first-fault metadata can predate trial or clear on local FIFO reset; no wire pacing or causality proof')
