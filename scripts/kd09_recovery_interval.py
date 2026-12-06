"""Pure post-pressure interval validation; no hardware admission or I/O."""
from decode_panel_rx_spacing import decode
from afxdp_fanin_live import raw_window
from kd09_fanin_provider import diagnostics_delta,snapshot
from afxdp_fanin_contract import validated_rx_delta,snapshot_check
FIELDS=('index','count','cursor','wrapped','session','cycle','free','pending','allocating','address','ordinal','event','flags')
def validate(before_raw,capture,history):
 if history.get('port')!=0 or not history.get('rows') or not history['rows'][-1]['event']&4:raise ValueError('Complete first-reject history required')
 expected={r['index']:r for r in history['rows']}
 if len(expected)!=len(history['rows']) or {r['index'] for r in history['rows']}!=set(range(len(expected))):raise ValueError('Incomplete/duplicate reference history')
 before=decode(before_raw);frames=raw_window(capture,9);rows=[decode(f) for f in frames]
 for r in [before]+rows:
  for key in ('tx_overflow','tx_reject_counters','tx_first_fault_raw'):
   if r[key]!=before[key]:raise ValueError('New/cleared TX diagnostic state during recovery')
  t=r['trace']
  if not t['valid'] or t['port']!=0 or t['total']!=len(expected):raise ValueError('Frozen history invalidated during recovery')
  for v in t['rows']:
   ref=expected.get(v['index'])
   if ref is None or any(v[k]!=ref[k] for k in FIELDS):raise ValueError('Frozen history epoch/content changed')
 after_raw=frames[-1];d=diagnostics_delta(before_raw,after_raw)
 rx=validated_rx_delta(snapshot(before_raw),snapshot(after_raw))
 if any(snapshot_check(snapshot(before_raw),snapshot(after_raw))):raise ValueError('New TX overflow')
 if min(rx[1:])<1 or not 0<=sum(rx)-2<=16:raise ValueError('Recovery RX/background conservation failed')
 if any(row['counter_deltas'][key] for row in d['tx_progress'] for key in ('link_down_edges','reset_rise_edges','inactive_cycles')):raise ValueError('Link/reset/inactive event during recovery')
 if d['tx_progress'][0]['counter_deltas']['accepted_byte_cycles']<=0:raise ValueError('No congested-output progress')
 if any(r['after']['flags']&12 for r in d['rx_spacing']):raise ValueError('RX diagnostic held/waiting')
 return dict(status='PASS_ATTACHED_RECOVERY_COUNTER_INTERVAL',rx_delta=rx,diagnostics=d,history_session=history['session'],history_rows=len(expected),scope='Requires separate byte-exact two-probe and owner/budget proof; no global clock-glitch or sustained recovery claim')
