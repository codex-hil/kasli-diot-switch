"""Offline archived isolation review; never authorizes execution or changes gates."""
import json,hashlib
from pathlib import Path
from plan_ekf_quiesce import make_plan,NICS
from ekf_baseline_admission import require_baseline
ROOT=Path(__file__).resolve().parents[1]
def review(inv,nm):
 p=make_plan(inv,nm)
 try:require_baseline(inv,nm)
 except ValueError as e:admission=dict(status='BLOCKED_EXISTING_BASELINE_GUARD',reason=str(e))
 else:admission=dict(status='OFFLINE_BASELINE_ELIGIBLE_NOT_AUTHORIZATION')
 for a in p['actions']:
  if a['device'] not in NICS:raise ValueError('Non-dedicated device')
  if a['kind']=='command':
   if set(a['apply'])&{'--permanent','--permanent-only','connection','modify','delete','networking'}:raise ValueError('Persistent/global action')
 return dict(status='REVIEW_ONLY_NOT_EXECUTABLE',existing_runner_admission=admission,plan=p,restoration_requirements=['Keep existing baseline guard unchanged; do not invoke oldrunner for disconnected state','Independent disconnected-baseline restoration design/test required before any apply','Fresh management route/interface exclusion and baseline/profiles under sorted3leases','Journal/fsync before each action; reverse all attempted mutations including timeout; bound I/O and readback','Restore previous per-device autoconnect/managed/IPv6/link values; preserve all profile bytes; report transient/new activation and retain leases on uncertain restore','One no-traffic quiesce/observe/restore trial only after qualification; no loadretry or5sstage'],source='https://networkmanager.pages.freedesktop.org/NetworkManager/NetworkManager/nmcli.html')
if __name__=='__main__':
 src=ROOT/'evidence/kd09-idle-hardware-v1-2026-10-27';o=src/'results';pins=json.loads((src/'result_hashes.json').read_text());names=['idle/static-0-inventory.json','idle/static-0-nm.json']
 for n in names:
  if hashlib.sha256((o/n).read_bytes()).hexdigest()!=pins[n]:raise ValueError('Changed archived source')
 out=ROOT/'evidence/kd09-quiesce-review-v1-2026-10-27';out.mkdir(exist_ok=True);r=review(*(json.loads((o/n).read_text()) for n in names));r['source_hashes']={n:pins[n] for n in names};(out/'plan-review.json').write_text(json.dumps(r,indent=2)+'\n');print(r['existing_runner_admission']['status'])
