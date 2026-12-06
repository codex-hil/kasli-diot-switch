"""Fresh two-source KD09 source proof gate. No discovery or tool execution."""
import hashlib,json,time
from pathlib import Path
from afxdp_fanin_live import source_proof,BANKS
SUSTAINED_PAIRS=(('enp23s0','enp21s0'),('enp25s0','enp21s0'))

def validate(proofs,*,review=source_proof):
 sources={s for s,_ in SUSTAINED_PAIRS}
 if not isinstance(proofs,dict) or set(proofs)!=sources:raise ValueError('Two exact source proof directories required')
 paths={s:Path(p).resolve(strict=True) for s,p in proofs.items()}
 if len(set(paths.values()))!=2:raise ValueError('Independent proof directories required')
 rows={}
 for src,dst in SUSTAINED_PAIRS:
  p=paths[src];q=review(p,src,dst,9)
  if type(q) is not int or q not in (1,2):raise ValueError('Qualified per-destination queue required')
  # Pin all existing files after the independent source proof replay.
  hashes={str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob('*')) if f.is_file()}
  if not hashes:raise ValueError('Source proof archive empty')
  rows[src]=dict(destination=dst,queue=q,source_bank=BANKS[src],directory=str(p),summary_mtime_ns=(p/'summary.json').stat().st_mtime_ns,files=hashes)
 if len({r['queue'] for r in rows.values()})!=1:raise ValueError('Both sources must map to same supported queue')
 return dict(status='TWO_CONTENTION_SOURCE_PROOFS_REVIEWED_NOT_HW_AUTHORIZATION',reviewed_unix_ns=time.time_ns(),sources=rows)

def recheck(receipt,*,now_ns=None):
 now=time.time_ns() if now_ns is None else now_ns
 if receipt.get('status')!='TWO_CONTENTION_SOURCE_PROOFS_REVIEWED_NOT_HW_AUTHORIZATION' or type(now) is not int or type(receipt.get('reviewed_unix_ns')) is not int or not 0<=now-receipt['reviewed_unix_ns']<=300_000_000_000:raise ValueError('Source proof receipt stale')
 rows=receipt['sources']
 if set(rows)!={s for s,_ in SUSTAINED_PAIRS}:raise ValueError('Missing source proof')
 for src,dst in SUSTAINED_PAIRS:
  row=rows[src]
  if row['destination']!=dst or row['source_bank']!=BANKS[src] or type(row['queue']) is not int or row['queue'] not in (1,2):raise ValueError('Changed source mapping')
  p=Path(row['directory'])
  stamp=(p/'summary.json').stat().st_mtime_ns
  if stamp!=row['summary_mtime_ns'] or not 0<=now-stamp<=300_000_000_000:raise ValueError('Original source proof older than5min or timestamp changed')
  actual={str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob('*')) if f.is_file()}
  if not actual or actual!=row['files']:raise ValueError('Changed source proof files')
 if len({r['queue'] for r in rows.values()})!=1:raise ValueError('Changed same-queue mapping')
 return True
