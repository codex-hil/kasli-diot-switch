"""Replay read-only stability observation without admitting policy changes."""
import json,hashlib
from pathlib import Path
from kd09_baseline_stability import review
from kd09_stability_live import read_only
ROOT=Path(__file__).resolve().parents[1]
def audit(p):
 o=p/'results';d=o/'observation'
 for n,h in json.loads((p/'result_hashes.json').read_text()).items():assert hashlib.sha256((o/n).read_bytes()).hexdigest()==h,n
 summary=json.loads((o/'summary.json').read_text());assert summary['status']=='PASS_READONLY_OBSERVATION_COMPLETED_NOT_POLICY_ADMISSION' and not summary['programmed'] and summary['pktgen_absent'] and summary['pcs_ready']
 saved=json.loads((d/'stability-result.json').read_text());rows=[json.loads((d/f'stability-{i}.json').read_text()) for i in range(3)];assert saved['observations']==rows
 r=review(rows);assert r==saved['review']==summary['review']
 command_rows=[]
 for f in d.glob('command-*.json'):
  c=json.loads(f.read_text());args=c['argv'];base=Path(args[1]).parent if args[0].endswith('python3') else Path('/unused');remote=Path('/home/codex-hil/kd09-stability-20261027-v1/results/observation')
  assert read_only(args,base,remote),args
  assert c['result']['rc']==0 and c['result']['timeout'] is False and c['result']['interrupted'] is False
  command_rows.append(c)
 for x in summary['final_xdp'].values():assert all(x[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id'))
 assert not (o/'remaining-processes.txt').read_text().strip()
 for x in json.loads((o/'postcheck.json').read_text()).values():assert x[0]['operstate']=='UP' and x[0]['promiscuity']==0 and not x[0].get('xdp')
 release=json.loads((p/'lease-release.json').read_text());assert release['local_reacquire'] and release['remote_session_closed']
 return dict(status='PASS_REPLAYED_READONLY_STABILITY_OBSERVATION',review=r,read_only_commands=len(command_rows),sample_intervals_ns=[b['monotonic_ns']-a['monotonic_ns'] for a,b in zip(rows,rows[1:])],leases_released=True,scope='Readonlyreportonly; no policyexecution/load/5sstage admission')
if __name__=='__main__':
 p=ROOT/'evidence/kd09-stability-hardware-v1-2026-10-27';r=audit(p);(p/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
