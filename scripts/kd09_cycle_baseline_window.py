"""Whole raw pre-load window qualifier. Never slices off settling transitions."""
from decode_panel_rx_spacing import StreamDecoder
from kd09_fanin_provider import window,diagnostics_delta
from afxdp_fanin_live import LinkNotReady
from panel_counter_window import validate
from rx_spacing_window import transport

def qualify(capture):
 if capture.get('status')!='VALID_COUNTER_PACKETS' or capture.get('version')!=9:raise ValueError('Exact KD09 complete capture required')
 raw=bytes.fromhex(capture['raw_hex']);decoder=StreamDecoder();decoded=decoder.feed(raw)
 if decoder.bad_packets or decoded!=capture['packets']:raise ValueError('Raw CRC/decoded replay mismatch')
 frames=[];offset=0
 while offset<len(raw):
  at=raw.find(b'KD\x09',offset)
  if at<0 or len(raw)-at<1371:break
  frames.append(raw[at:at+1371]);offset=at+1371
 # Validate all complete packets/counters before deciding LinkNotReady eligibility.
 if not validate(decoded,9) or not transport(decoded):raise ValueError('Complete raw schema/freshness invalid')
 for a,b in zip(decoded,decoded[1:]):
  if a['tx_overflow']!=b['tx_overflow']:raise ValueError('Overflow changed before baseline')
  for x,y in zip(a['banks'],b['banks']):
   if any(y['counters'][k]<v or k!='checked_eof' and y['counters'][k]!=v for k,v in x['counters'].items()):raise ValueError('RX error/decreased counter before baseline')
 if any(any(b['first_fault_raw'] for b in r['banks']) or r['tx_overflow'][3] for r in decoded):raise ValueError('RX fault/CPU history invalid')
 if any(r['link_mask']!=7 for r in decoded):raise LinkNotReady('Whole candidate window contains down link; no transition slicing')
 window(frames)
 diag=diagnostics_delta(frames[0],frames[-1])
 if any(row['counter_deltas'][k] for row in diag['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles')):raise ValueError('Whole all-UP window still contains reset/link/inactive transition')
 return dict(status='WHOLE_PRELOAD_KD09_WINDOW_STABLE',packet_count=len(frames),raw_last_hex=frames[-1].hex(),diagnostics=diag,scope='Preload observation only; not cyclic traffic or whole fixture PASS')
