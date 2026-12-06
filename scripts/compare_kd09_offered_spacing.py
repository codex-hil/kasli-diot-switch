"""Offline comparison of pinned physical archives; no device access."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES=(
 ('20k_5s','kd09-quiesced-five-hardware-v1-2026-10-27','5f536787a7843aee6799479233f4df19ea5a15fec6a2a47919eb401209320b37','40ea44973748c1368fb16b96098fb02a6b68dafd94c5c605fda3e7b0a6654e36',20000,100000),
 ('80k_1p25s','kd09-high-rate-hardware-v1-2026-10-27','d74e3ce44e612979ee615f6bbe9d0a4010f412ed113f0bfdabf359bad2773cfd','76ba24daf4230f28c8bb2a2ff5ae0c50294bd305b0e7d8dec8f86d0709e7fb50',80000,100000),
 ('80k_10s','kd09-long-hardware-v1-2026-10-27','8e940747a6bef40d991f13cc66f6e38ea974acd74b2437fa6bf63ff05cc12357','f1a9cdc78f86f3f8497d2a161380411dde397e0b2361a073529f5d034f6fc317',80000,800000))
def compare():
 rows=[]
 for label,directory,audit_hash,manifest_hash,pps,count in CASES:
  p=ROOT/'evidence'/directory
  for name,h in (('audit.json',audit_hash),('result_hashes.json',manifest_hash)):
   if hashlib.sha256((p/name).read_bytes()).hexdigest()!=h:raise ValueError('Changed pinned archive')
  for name,h in json.loads((p/'result_hashes.json').read_text()).items():
   if hashlib.sha256((p/'results'/name).read_bytes()).hexdigest()!=h:raise ValueError('Changed raw result')
  a=json.loads((p/'audit.json').read_text());s=a['trial_diagnostics']['rx_spacing'][2]['counter_deltas']
  if a['trial']['count']!=count or a['rx_delta']!=[0,0,count] or any(a['tx_delta']) or a['trial']['unattributed_ingress']:raise ValueError('Incomparable traffic accounting')
  if s['pairs']!=count-1 or s['matching_eofs']!=count or s['error_frames'] or s['invalidations']:raise ValueError('Unqualified interval window')
  cumulative=[s['below_'+str(n)] for n in (2000,3125,5000,6250)]
  if cumulative!=sorted(cumulative) or cumulative[-1]>s['pairs']:raise ValueError('Invalid cumulative buckets')
  bins=[cumulative[0]]+[b-a for a,b in zip(cumulative,cumulative[1:])]+[s['pairs']-cumulative[-1]]
  rows.append(dict(label=label,requested_pps=pps,historical_whole_status=a['status'],kernel_offered_ns=a['kernel_offered_ns'],count=count,kernel_average_frames_per_second=count*1e9/a['kernel_offered_ns'],source_rx_pairs=s['pairs'],interval_bins=bins,nominal_rx_cycles_at_125MHz=125000000/pps))
 return dict(status='PINNED_ARCHIVE_COMPARISON_ONLY',rows=rows,interval_bin_bounds_cycles=['<2000','[2000,3125)','[3125,5000)','[5000,6250)','>=6250'],scope='RX local-clock shape only; lifetime minimum excluded; no calibrated wire timing or causality proof. Historical5s restoration FAIL retained.')
if __name__=='__main__':print(json.dumps(compare(),indent=2))
