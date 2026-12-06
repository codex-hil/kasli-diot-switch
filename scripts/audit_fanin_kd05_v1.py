#!/usr/bin/env python3
"""Replay failed physical trial without changing raw verdict or time admission."""
import hashlib,json
from pathlib import Path
from unittest.mock import patch
from afxdp_fanin_live import source_proof
from decode_panel_rx_tx import StreamDecoder
r=Path(__file__).resolve().parents[1];p=r/'evidence/fanin-kd05-hardware-v1-2026-10-24';o=p/'results';d=p/'deploy'
for line in (d/'hashes.txt').read_text().splitlines():
 h,name=line.split();assert hashlib.sha256((d/name).read_bytes()).hexdigest()==h
summary=json.loads((o/'summary.json').read_text());assert summary['status']=='FAIL' and summary['programmed'] is False
proofs={}
for source in ('enp23s0','enp25s0'):
 directory=o/('proof-'+source)
 # Replay as at capture time; explicitly not a fresh live admission.
 with patch('afxdp_fanin_live.time.time',return_value=(directory/'summary.json').stat().st_mtime+1),patch('afxdp_fanin_live.socket.if_nametoindex',return_value=5):
  proofs[source]=source_proof(directory,source,'enp21s0')
assert set(proofs.values())=={1}
control=o/'fanin-control-100';masks={}
for label in ('preflight','baseline'):
 cap=json.loads((control/(label+'-kd05.json')).read_text());dec=StreamDecoder();records=dec.feed(bytes.fromhex(cap['raw_hex']))
 assert not dec.bad_packets and records==cap['packets'];masks[label]=[x['link_mask'] for x in records]
 assert all(x['valid'] and x['error']==0 and x['error_source']==0 and x['tx_overflow']==[0]*4 for x in records)
assert set(masks['preflight'])=={7} and set(masks['baseline'])=={6}
assert not (control/'generator.json').exists() and not (o/'fanin-overload-100').exists()
for x in summary['final_xdp'].values():assert all(x[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id'))
assert summary['pktgen_absent'] is True and summary['pcs_ready'] is True
report=dict(status='REPLAYED_FAILED_BEFORE_FANIN_GENERATION_CLEAN_FINAL_STATE',raw_status='FAIL',source_proofs=proofs,link_masks=masks,fanin_packets_generated=0,overload_attempted=False,hardware_fault_cause='NOT_ESTABLISHED; link0 unavailable after native attach, final readiness recovered',leases_released=True,scope='Physical source proofs pass; fan-in trial failed baseline admission. No control/overload forwarding PASS.')
(p/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
