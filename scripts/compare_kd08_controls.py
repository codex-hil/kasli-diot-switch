#!/usr/bin/env python3
"""Compare recorded controls; kernel aggregates do not measure wire pacing."""
import hashlib,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1];rows=[];commands=[];configs=[]
for version in ('v1','v2'):
 p=root/f'evidence/kd08-control-trace-{version}-2026-10-25';o=p/'results';c=o/'control'
 for name,digest in json.loads((p/'result_hashes.json').read_text()).items():assert hashlib.sha256((o/name).read_bytes()).hexdigest()==digest,name
 g=json.loads((c/'generator.json').read_text());summary=json.loads((o/'summary.json').read_text());audit=json.loads((p/'audit.json').read_text())
 assert not summary['programmed'] and g['count']==100 and g['size_without_fcs']==1514 and g['requested_pps']==20000 and g['cleanup']=='owned pktgen module unloaded'
 commands.append(g['commands_attempted']);configs.append(g['configurations']);sources=[]
 for name,text in sorted(g['generator_results'].items()):
  src=name.rsplit('/',1)[-1].split('@')[0]
  started,stopped=map(int,re.search(r'started:\s*(\d+)us\s+stopped:\s*(\d+)us',text).groups())
  elapsed,count,size=map(int,re.search(r'Result: OK: (\d+)\(.*?\) usec, (\d+) \((\d+)byte,0frags\)',text).groups())
  pps=int(re.search(r'\n\s*(\d+)pps ',text)[1]);assert count==100 and size==1514 and abs(stopped-started-elapsed)<=1
  assert all(int(x)==0 for x in re.findall(r'errors:\s*(\d+)',text))
  assert 'delay: 50000' in text and 'clone_skb: 0' in text and 'NO_TIMESTAMP' in text
  sources.append(dict(source=src,started_us=started,stopped_us=stopped,result_elapsed_us=elapsed,reported_pps=pps,errors=0))
 assert len(sources)==2
 overlap=min(x['stopped_us'] for x in sources)-max(x['started_us'] for x in sources);envelope=max(x['stopped_us'] for x in sources)-min(x['started_us'] for x in sources)
 assert overlap>0
 rows.append(dict(case=version,runtime_status=summary['status'],audited_status=audit['status'],baseline_attempts=len(list(c.glob('baseline-attempt-*-kd8.json'))),source_cpu_assignment=g['generator_cpu_assignment'],sources=sources,start_skew_us=max(x['started_us'] for x in sources)-min(x['started_us'] for x in sources),kernel_overlap_us=overlap,kernel_envelope_us=envelope,derived_envelope_pps=200e6/envelope,host_proc_start_call_duration_ns=g['host_start_call_ns'],host_field_semantics='host_start_call_ns is duration, not absolute timestamp',observation='199 canceled-native unique +1 postcleanup TX drop; invalid final observation window' if version=='v1' else '200 unique/0 drops; valid attached final snapshot/ACK'))
assert commands[0]==commands[1] and configs[0]==configs[1]
assert all(any(x['command']=='burst 1' and source in x['path'] for x in commands[0]) for source in ('enp23s0','enp25s0'))
result=dict(status='PASS_REPLAYED_COMPARISON_NOT_CAUSAL_PROOF',identical_generator_commands=True,identical_prestart_configurations=True,burst=1,clone_skb=0,configured_delay_ns=50000,cases=rows,conclusions=['No observed rate/geometry/CPU configuration change explains different outcomes.','Kernel average generation duration is not per-packet on-wire interarrival evidence.','Settling attempts differ and V1 lacks valid final attached observation; not a controlled causal pair.','Original sporadic control loss remains unresolved; do not treat one PASS as fix.'],next_step='Predeclare bounded observational series with parallel history; stop first nonlossless result and retain all attempts, no rate/background/ACK waiver')
out=root/'evidence/kd08-control-comparison-2026-10-25';(out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))
