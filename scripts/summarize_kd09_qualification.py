"""Offline reproducible qualification matrix; replays immutable raw archives."""
import hashlib,importlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES=(
 ('single20k1s','kd09-quiesced-hardware-v1-2026-10-27','audit_kd09_quiesced'),
 ('single20k5s','kd09-quiesced-five-hardware-v1-2026-10-27','audit_kd09_quiesced_five'),
 ('single80k1p25s','kd09-high-rate-hardware-v1-2026-10-27','audit_kd09_high_rate'),
 ('single80k10s','kd09-long-hardware-v1-2026-10-27','audit_kd09_long'),
 ('cycle_v1','kd09-cycle-hardware-v1-2026-10-27','audit_kd09_cycle'),
 ('cycle_settling_v2','kd09-cycle-settling-hardware-v1-2026-10-27','audit_kd09_cycle_settling'),
 ('cycle_ack_v3','kd09-cycle-ack-fixed-hardware-v1-2026-10-27','audit_kd09_cycle_ack_fixed'),
 ('single60B80k1p25s','kd09-short-hardware-v1-2026-10-28','audit_kd09_short'),
 ('single512B80k1p25s','kd09-medium-hardware-v1-2026-10-28','audit_kd09_medium'),
 ('contention_v1','kd09-contention-hardware-v1-2026-10-31','audit_kd09_contention'),
 ('contention_parser_v2','kd09-contention-hardware-v2-2026-10-31','audit_kd09_contention_v2'),
 ('contention_10s','kd09-contention-long-hardware-v1-2026-11-04','audit_kd09_contention_long'))
def summarize():
 rows=[]
 for name,directory,module in CASES:
  p=ROOT/'evidence'/directory;archived=json.loads((p/'audit.json').read_text());actual=importlib.import_module(module).audit(p)
  if actual!=archived:raise ValueError('Independent replay differs from archived audit: '+directory)
  if actual.get('leases_released') is not True:raise ValueError('Released leases required')
  rows.append(dict(case=name,status=actual['status'],whole_pass=actual['status'].startswith('PASS_'),evidence=str(p.relative_to(ROOT)),audit_sha256=hashlib.sha256((p/'audit.json').read_bytes()).hexdigest(),raw_manifest_sha256=hashlib.sha256((p/'result_hashes.json').read_bytes()).hexdigest()))
 bit=ROOT/'evidence/panel3-kd09-bitstream-v1-2026-10-26/output/panel3-kd09-rxspacing.bit'
 if hashlib.sha256(bit.read_bytes()).hexdigest()!='cad0cdcde78cb3d90dbe38385e77d5292b7d4d2ef2f65716a334337a687fcb8a':raise ValueError('Retained artifact mismatch')
 return dict(status='REPLAYED_QUALIFICATION_MATRIX_NOT_GLOBAL_SIGNOFF',configuration='KD09/3SFP/W8/125MHz/4KiB/64FDB/CPUdisabled/UART9',rows=rows,unqualified=['full11port/CPUenabled','minimumframe sustained maxpacket-rate','multi-minute/hour contention, multiple offered loads and fairness','independent calibrated wire pacing/latency/jitter','unbounded soak/powerloss','rootcause of historical intermittent20k loss'],scope='Finite single-source60/512/1514B plus ONE10s cyclic1514B/requested80kpps per source and ONE1.25s plus ONE10s two-to-one expected-congestion/recovery PASS; prior failures retained; no new hardware actions')
if __name__=='__main__':print(json.dumps(summarize(),indent=2))
