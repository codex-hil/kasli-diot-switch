#!/usr/bin/env python3
"""Compare queue-input traces without treating synthetic timing as a PHY replay."""
import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'evidence/switch-grouped-fanin-v1-2026-10-25'
hp=r/'evidence/kd08-first-reject-v1-2026-10-25/results/overload/history-assembled.json'
def facts(data):
 rows=data['rows'];commits=[x for x in rows if x['event']&6 and x['pending']==190][-4:]
 unsafe=[x for x in rows if x['event']&16][0];reject=rows[-1]
 assert len(commits)==4 and reject['event']&4
 return dict(last_four_mtu_commit_gaps_cycles=[b['cycle']-a['cycle'] for a,b in zip(commits,commits[1:])],first_unsafe=dict(free=unsafe['free'],pending=unsafe['pending']),first_reject=dict(free=reject['free'],pending=reject['pending']),unsafe_to_reject_cycles=reject['cycle']-unsafe['cycle'])
manifest=json.loads((hp.parents[2]/'result_hashes.json').read_text())
assert hashlib.sha256(hp.read_bytes()).hexdigest()==manifest['overload/history-assembled.json']
physical=dict(case='hardware overload, requested80kpps/source',source=str(hp.relative_to(r)),sha256=hashlib.sha256(hp.read_bytes()).hexdigest(),facts=facts(json.loads(hp.read_text())))
simulated=[]
for f in sorted(out.glob('batch*-history.json')):
 simulated.append(dict(case=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),facts=facts(json.loads(f.read_text()))))
assert len(simulated)==6
result=dict(status='PASS_QUEUE_TRACE_FACTS_NOT_CAUSAL_IDENTIFICATION',physical=physical,simulated=simulated,scope='Both are output-queue input records. Hardware overload is not the sporadic20k control. Synthetic source patterns/clock phases differ; matching geometry does not identify NIC pacing or the lost control frame.')
(out/'queue-history-comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
