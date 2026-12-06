"""Correlate passive records with observed lifecycle timestamps; no causality claim."""
from collections import Counter
from kd09_passive_headers import classify
PHASES=('before_attach','attach','attached_idle','detach','after_detach')
def analyze(capture,markers):
 if capture.get('status')!='PASS_BOUNDED_PASSIVE_OBSERVATION':raise ValueError('Complete passive capture required')
 start,end=capture.get('started_ns'),capture.get('ended_ns')
 times=[markers.get(k) for k in ('attach_begin_ns','ready_ns','detach_begin_ns','detached_ns')]
 if any(type(v) is not int or v<0 for v in [start,end]+times) or [start]+times+[end]!=sorted([start]+times+[end]):raise ValueError('Complete ordered same-clock timestamps required')
 stats=capture.get('socket_statistics',{})
 if set(stats)!=set(('enp21s0','enp23s0','enp25s0')):raise ValueError('Exact socket statistics required')
 for s in stats.values():
  if set(s)!=set(('packets','drops')) or any(type(v) is not int or v<0 for v in s.values()):raise ValueError('Invalid socket totals')
 counts=Counter();last=start
 for r in capture['rows']:
  t=r['monotonic_ns']
  if type(t) is not int or not last<=t<=end or r['interface'] not in stats or type(r['packet_type']) is not int:raise ValueError('Bad record time/interface/direction')
  last=t
  raw=bytes.fromhex(r['header_hex'])
  # Re-decode only fields available in archived64B; parser originally saw128B.
  decoded=classify(raw)
  if any(r['decoded'].get(k)!=v for k,v in decoded.items()):raise ValueError('Header/cache mismatch')
  i=sum(t>=v for v in times)
  counts[(PHASES[i],r['interface'],r['packet_type'],decoded['protocol'])]+=1
 return dict(status='PASS_OFFLINE_PHASE_CORRELATION',counts=[dict(phase=k[0],interface=k[1],packet_type=k[2],protocol=k[3],count=v) for k,v in sorted(counts.items())],capture_uncapped_no_socket_drops=not capture.get('capped',True) and all(s['drops']==0 for s in stats.values()),scope='Observed timestamp correlation only; kernel-visible selected traffic, no causal identification and no retrospective attribution to previous22frames')
