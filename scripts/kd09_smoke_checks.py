"""Pure replay of passive RX telemetry for the24case finite smoke; no I/O."""
from afxdp_fanin_live import raw_window
from kd09_fanin_provider import diagnostics_delta

def assess(before,after):
 a,b=raw_window(before,9)[-1],raw_window(after,9)[-1]
 d=diagnostics_delta(a,b)
 for row in d['rx_spacing']:
  v=row['counter_deltas']
  if row['after']['flags']&12:raise ValueError('RX monitor held/waiting after smoke')
  if v['raw_eofs']<8 or v['matching_eofs']<2 or v['pairs']<1:raise ValueError('Missing expected finite smoke RX observations')
  if v['error_frames'] or v['timer_expiries']:raise ValueError('RX error/expiry during smoke')
 return dict(status='PASS_PASSIVE_RX_SMOKE_COUNTERS',diagnostics=d,scope='Shape-only local RX intervals; invalidations expected from60/512Bframes; no CRC, wire-rate, simultaneous snapshot or physical arrival timing signoff')
