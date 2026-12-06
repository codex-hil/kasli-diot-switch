"""Offline archived three-source proof review; never consult current NICs/clock."""
import hashlib,json
SUSTAINED_PAIRS=(('enp23s0','enp21s0'),('enp25s0','enp21s0'))
from afxdp_background_review import generator_check,review
from afxdp_fanin_live import BANKS
from kd09_sustained_contract import NATIVE_SHA

def replay(stage):
 load=lambda p:json.loads(p.read_text())
 receipt=load(stage/'trial/source-proofs.json');rows=receipt['sources']
 if receipt['status']!='TWO_CONTENTION_SOURCE_PROOFS_REVIEWED_NOT_HW_AUTHORIZATION' or set(rows)!={s for s,_ in SUSTAINED_PAIRS}:raise ValueError('Two reviewed source archives required')
 pins=[h for h,n in (line.split(maxsplit=1) for line in (stage/'hashes.txt').read_text().splitlines()) if n=='afxdp_rx_probe']
 if pins!=[NATIVE_SHA]:raise ValueError('Source proof native pin mismatch')
 if len({r['queue'] for r in rows.values()})!=1:raise ValueError('Sources not on same queue')
 for src,dst in SUSTAINED_PAIRS:
  row=rows[src];p=stage/('proof-'+src)
  actual={str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob('*')) if f.is_file()}
  if not actual or actual!=row['files']:raise ValueError('Changed source proof archive')
  age=receipt['reviewed_unix_ns']-row['summary_mtime_ns']
  if not 0<=age<=300000000000 or row['destination']!=dst or row['source_bank']!=BANKS[src] or row['queue'] not in (1,2):raise ValueError('Source identity/queue/originalage invalid')
  s=load(p/'summary.json');r=load(p/'receiver.json')
  if s['status']!='PASS_BACKGROUND_RX_TRIAL' or review(r,1000,BANKS[src])!=s['background_review'] or s['rx_queue']!=row['queue']:raise ValueError('Source proof replay failed')
  if s['static_policy_review']['status']!='PASS_OBSERVED_STATIC_POLICY' or any(s[k] is not True for k in ('independent_xdp_empty','independent_pcs_ready','pktgen_absent_after')):raise ValueError('Source cleanup/policy proof missing')
  generator_check(load(p/'generator.json'),src,dst,1000,60,1000)
  generator_check(load(stage/('rss-'+src+'.json')),src,dst,1000,60,1000)
  for k in ('before','after_child','after_cleanup'):
   x=r[k]
   if type(x['ifindex']) is not int or x['ifindex']<=0 or any(x[n]!=0 for n in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):raise ValueError('Source XDP not clean')
  if len({r[k]['ifindex'] for k in ('before','after_child','after_cleanup')})!=1:raise ValueError('Proof interface changed')
 return dict(status='PASS_ARCHIVED_TWO_CONTENTION_SOURCE_PROOFS_AND_CALIBRATIONS',calibration_frames=2000,proof_frames=2000)
