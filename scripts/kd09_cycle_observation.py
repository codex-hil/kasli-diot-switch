"""Validate attached raw KD09 and all-three-NIC snapshots; offline only."""
from kd09_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import validated_rx_delta,snapshot_check
from afxdp_trial_checks import nic_delta
from kd09_cycle_deadlines import NICS,deadlines

def validate(before_raw,after_raw,before_nic,after_nic,owners,receive_deadlines,bank_map):
 first,last=deadlines(receive_deadlines)
 if set(owners)!=NICS or any(type(v) is not int or not 0<v<=0xffffffff for v in owners.values()) or len(set(owners.values()))!=3:raise ValueError('Exact distinct native owners required')
 if set(before_nic)!=NICS or set(after_nic)!=NICS:raise ValueError('All three NIC observations required')
 if set(bank_map)!=NICS or any(type(v) is not int for v in bank_map.values()) or set(bank_map.values())!={0,1,2}:raise ValueError('Independently proven bijective source-bank map required')
 delta={}
 for n in NICS:
  b,a=before_nic[n],after_nic[n]
  for row in (b,a):
   if type(row.get('owned')) is not int or row['owned']!=owners[n] or type(row.get('ifindex')) is not int or row['ifindex']<=0 or type(row.get('monotonic_ns')) is not int:raise ValueError('Attached NIC owner/schema invalid')
  if b['ifindex']!=a['ifindex'] or not 0<=b['monotonic_ns']<first<=last<=a['monotonic_ns']<=first+9_000_000_000:raise ValueError('NIC identity/attached timing invalid')
  delta[n]=nic_delta(b['stats'],a['stats'])
 b,a=snapshot(before_raw),snapshot(after_raw)
 rx=validated_rx_delta(b,a);tx=snapshot_check(b,a);diag=diagnostics_delta(before_raw,after_raw)
 clean=not any(row['counter_deltas'][k] for row in diag['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles'))
 if not clean:raise ValueError('Link/reset/inactive during attached trial')
 return dict(accounting=dict(rx_delta=rx,tx_delta=tx,bank_map=dict(bank_map),link_reset_clean=True),nic_deltas=delta,diagnostics=diag,scope='Raw attached observation only; requires three source proofs/native transcripts/sequence conservation/V2 restoration')
