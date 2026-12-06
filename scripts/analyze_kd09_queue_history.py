"""Offline facts from independently replayed KD09 output queue histories."""
import hashlib,json
from pathlib import Path

def facts(history):
 rows=history['rows']
 if history['port']!=0 or not rows or history['wrapped']:raise ValueError('Complete unwrapped output0 history required')
 if [r['index'] for r in rows]!=list(range(len(rows))):raise ValueError('Missing/duplicate rows')
 if any(r['session']!=history['session'] for r in rows):raise ValueError('Mixed sessions')
 if any(b['cycle']<a['cycle'] for a,b in zip(rows,rows[1:])):raise ValueError('Nonmonotonic history')
 unsafe=[r for r in rows if r['event']&16]
 rejected=[r for r in rows if r['event']&4]
 if len(unsafe)!=1 or len(rejected)!=1 or rejected[0]!=rows[-1]:raise ValueError('Exact first unsafe and terminal reject required')
 u,r=unsafe[0],rejected[0]
 if u['pending']<=u['free'] or r['pending']<=r['free']:raise ValueError('Expected headroom failure geometry absent')
 commits=[x for x in rows if x['event']&2 and not x['event']&4 and x['pending']==190]
 return dict(rows=len(rows),session=history['session'],first_unsafe={k:u[k] for k in ('cycle','free','pending')},first_reject={k:r[k] for k in ('cycle','free','pending')},unsafe_to_reject_cycles=r['cycle']-u['cycle'],free_word_change_after_unsafe=r['free']-u['free'],last_mtu_commit_gaps_cycles=[b['cycle']-a['cycle'] for a,b in zip(commits[-4:],commits[-4:][1:])],credits_after_unsafe=[dict(cycles_after_unsafe=x['cycle']-u['cycle'],free=x['free'],pending=x['pending']) for x in rows if x['cycle']>=u['cycle'] and x['event']&32])

def main():
 root=Path(__file__).resolve().parents[1];cases=[]
 for name,status in [('kd09-pressure','PASS_REPLAYED_FINITE_PRESSURE_WITH_HISTORY'),('kd09-recovery','PASS_REPLAYED_FINITE_PRESSURE_AND_ATTACHED_RECOVERY')]:
  p=root/'evidence'/(name+'-hardware-v1-2026-10-26');a=json.loads((p/'audit.json').read_text())
  if a['status']!=status:raise ValueError('Independent replay prerequisite missing')
  pins=json.loads((p/'result_hashes.json').read_text())
  for path,digest in pins.items():
   if hashlib.sha256((p/'results'/path).read_bytes()).hexdigest()!=digest:raise ValueError('Changed physical evidence')
  h=p/'results/overload/history-assembled.json';history=json.loads(h.read_text())
  if history!=a['history']:raise ValueError('Audit/reference history mismatch')
  cases.append(dict(evidence=str(p.relative_to(root)),audit_sha256=hashlib.sha256((p/'audit.json').read_bytes()).hexdigest(),history_sha256=hashlib.sha256(h.read_bytes()).hexdigest(),grade=a['grade'],facts=facts(history)))
 out=root/'evidence/kd09-queue-history-review-v1-2026-10-26';out.mkdir(exist_ok=True)
 result=dict(status='PASS_OFFLINE_QUEUE_FACTS',cases=cases,limitations=['Separate finite pressure experiments; no cross-run clock alignment','Records describe output queue allocation/credit geometry, not physical wire timing','Bounded background ingress prevents exact per-frame drop attribution','No identification of historical sporadic20k loss or host/NIC/SFP cause','Attached recovery succeeds before teardown; teardown can invalidate local trace'])
 (out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
