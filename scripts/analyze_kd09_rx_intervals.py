#!/usr/bin/env python3
"""Per-port interpretation of replayed KD09 intervals; no hardware/runtime changes."""
import argparse,json,hashlib
from pathlib import Path

def quality(row):
 reasons=[];d=row['counter_deltas']
 for name in ('invalidations','error_frames','timer_expiries'):
  if d[name]:reasons.append(name+' changed')
 for key in ('before','after'):
  v=row[key];f=v['flags']
  if f&12:reasons.append(key+' held/waiting')
  if not 0<=v['below_2000']<=v['below_3125']<=v['below_5000']<=v['below_6250']<=v['pairs']<=v['matching_eofs']<=v['raw_eofs']:reasons.append(key+' inconsistent totals')
  if v['error_frames']>v['raw_eofs']:reasons.append(key+' inconsistent errors')
  if f&2:
   if not v['pairs'] or not 0<v['minimum_interval']<(1<<64)-1:reasons.append(key+' inconsistent minimum')
   for bound,name in ((2000,'below_2000'),(3125,'below_3125'),(5000,'below_5000'),(6250,'below_6250')):
    if bool(v[name])!=(v['minimum_interval']<bound):reasons.append(key+' inconsistent minimum/bin')
  elif v['pairs'] or v['minimum_interval']!=(1<<64)-1:reasons.append(key+' invalid minimum sentinel')
 return reasons

def analyze(audit):
 if audit['status'] not in ('PASS_REPLAYED_FINITE_LOSSLESS_CONTROL','PASS_REPLAYED_FINITE_PRESSURE_WITH_HISTORY'):raise ValueError('Independent native accounting and raw replay must pass first')
 diag=audit['rx_spacing_observation']['diagnostics'];ports=[]
 for row in diag['rx_spacing']:
  d=row['counter_deltas'];reasons=quality(row)
  cumulative=[d[n] for n in ('below_2000','below_3125','below_5000','below_6250')]+[d['pairs']]
  if cumulative!=sorted(cumulative) or cumulative[0]<0:reasons.append('inconsistent interval delta bins')
  if d['pairs']<1:reasons.append('no new pairs')
  bins=[cumulative[0]]+[y-x for x,y in zip(cumulative,cumulative[1:])]
  new_min=row['after']['minimum_interval'] if row['lifetime_minimum_decreased'] and not reasons else None
  ports.append(dict(port=row['port'],qualified_counter_interval=not reasons,reasons=reasons,raw_eofs=d['raw_eofs'],matching_eofs=d['matching_eofs'],pairs=d['pairs'],disjoint_bins_cycles=dict(zip(('<2000','2000..3124','3125..4999','5000..6249','>=6250'),bins)),new_lifetime_minimum_in_window_cycles=new_min,nominal_min_us_at_125MHz=new_min/125 if new_min is not None else None,short_intervals_below_2000_cycles_observed=not reasons and d['below_2000']>0))
 return dict(status='REPLAYED_PER_PORT_RX_INTERVAL_OBSERVATIONS',native_grade=audit['grade'],whole_window_clean=diag['rx_spacing_window_clean'],nominal_rx_clock_hz=125000000,ports=ports,limits=['Derived only from raw-replayed, fresh and monotonic KD09 counter intervals; per-port qualification is independent of whole-window flag','Shape/no-RX_ERROR matching only; native CRC/error/source/conservation gates are separate and required','125MHz conversions nominal, not calibrated physical-wire timestamps; ports sampled sequentially with no cross-port alignment','Lifetime minimum is reported as new inside this window only when decreased; not generally a per-trial minimum','Short intervals in a lossless run do not prove the cause of historical losses or identify host/NIC/SFP stages'])
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path);a=p.parse_args()
 raw=(a.evidence/'audit.json').read_bytes();result=analyze(json.loads(raw));result['audit_sha256']=hashlib.sha256(raw).hexdigest();(a.evidence/'rx-interval-analysis.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
