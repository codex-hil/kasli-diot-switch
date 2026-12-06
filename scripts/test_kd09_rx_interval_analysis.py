#!/usr/bin/env python3
"""Interpretation negative controls; physical input remains immutable."""
import copy,json
from pathlib import Path
from analyze_kd09_rx_intervals import analyze
p=Path(__file__).resolve().parents[1]/'evidence/kd09-control-hardware-v1-2026-10-26/audit.json'
a=json.loads(p.read_text());r=analyze(a)
assert not r['whole_window_clean'] and not r['ports'][0]['qualified_counter_interval']
assert all(x['qualified_counter_interval'] and x['pairs']==99 and x['matching_eofs']==100 and x['new_lifetime_minimum_in_window_cycles']==1538 and x['nominal_min_us_at_125MHz']==12.304 for x in r['ports'][1:])
for fault in ('invalidate','held','errors','expiry','minimum','bin_delta','no_pairs','old_min'):
 b=copy.deepcopy(a);row=b['rx_spacing_observation']['diagnostics']['rx_spacing'][1]
 if fault=='invalidate':row['counter_deltas']['invalidations']=1
 if fault=='held':row['after']['flags']|=4
 if fault=='errors':row['counter_deltas']['error_frames']=1
 if fault=='expiry':row['counter_deltas']['timer_expiries']=1
 if fault=='minimum':row['after']['minimum_interval']=10000
 if fault=='bin_delta':row['counter_deltas']['below_2000']=999
 if fault=='no_pairs':row['counter_deltas']['pairs']=0
 if fault=='old_min':row['lifetime_minimum_decreased']=False
 x=analyze(b)['ports'][1]
 if fault=='old_min':assert x['new_lifetime_minimum_in_window_cycles'] is None
 else:assert not x['qualified_counter_interval'] and x['new_lifetime_minimum_in_window_cycles'] is None
b=copy.deepcopy(a);b['status']='FAIL_CONTROL'
try:analyze(b)
except ValueError:pass
else:raise AssertionError('Failed native accounting admitted')
pressure=json.loads((p.parent.parent/'kd09-pressure-hardware-v1-2026-10-26/audit.json').read_text())
x=analyze(pressure)
assert pressure['grade']['missing']==pressure['grade']['tx_overflow']==93
assert all(r['qualified_counter_interval'] and r['pairs']==99 and r['disjoint_bins_cycles']['<2000']==98 and r['new_lifetime_minimum_in_window_cycles'] is None for r in x['ports'][1:])
print('PASS per-port analysis,8counter/quality/minimum controls failed-native rejection and pressure old-minimum guard; offline replay only')
