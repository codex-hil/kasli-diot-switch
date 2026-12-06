"""Static/offline short-frame limits; no execution of native hardware paths."""
import hashlib,json
from pathlib import Path
from panel_pktgen_calibrate import validate
ROOT=Path(__file__).resolve().parents[1]
def review():
 validate('enp23s0','enp21s0',100000,60,80000)
 try:validate('enp23s0','enp21s0',800000,60,80000)
 except ValueError:generic_large_rejected=True
 else:raise ValueError('Generic count guard unexpectedly relaxed')
 source=ROOT/'tools/loadtest/afxdp_rx_probe.c';sequence=ROOT/'tools/loadtest/afxdp_sequence.h'
 if 'count==800000 && size==1514' not in source.read_text() or 'count!=800000||size!=1514' not in sequence.read_text():raise ValueError('Special native tuple changed; rereview required')
 histories={}
 for name in ('ekf-cpusplit-summary.json','ekf-rx4096-ready-summary.json','pktgen-batched-cycle-summary.json'):
  p=ROOT/'evidence'/name;histories[name]=dict(status=json.loads(p.read_text())['status'],sha256=hashlib.sha256(p.read_bytes()).hexdigest(),scope='Historical other image/harness; not KD09 measured failure attribution')
 return dict(status='OFFLINE_LIMITS_REVIEW_NOT_HW_ADMISSION',source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,sequence,ROOT/'scripts/panel_pktgen_calibrate.py')},ordinary_receiver_max_count=100000,special_receiver=dict(count=800000,size=1514,receive_ms=35000),generic_800k_60_rejected=generic_large_rejected,short_frame=dict(size_without_fcs=60,wire_bytes_with_fcs_preamble_ifg=84,theoretical_1Gbps_pps=1000000000/(84*8),requested80k_wire_bps=80000*84*8),candidate=dict(scope='Finite short-frame behavior ONLY, not maxpacket-rate/longduration',source='enp23s0',destination='enp21s0',count=100000,size=60,requested_pps=80000,nominal_generation_ns=1250000000,status='NEEDS_SEPARATE_CLOSED_CONTRACT_AND_REPLAY_QUALIFICATION'),historical_host_limits=histories,next_offline='Qualify separate finite60B plan/transcript/receiver accounting with unchanged V2/owner/ACK/deadline guards before new physical scope')
if __name__=='__main__':print(json.dumps(review(),indent=2))
