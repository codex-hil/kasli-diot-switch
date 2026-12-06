#!/usr/bin/env python3
"""Exact KD08 offline report gate before bitgen, no hardware signoff."""
import hashlib,json,subprocess,sys
from pathlib import Path
from check_panel_trace_graph import check as graph
from check_panel_trace_resets import check as resets
from check_panel_trace_session import check as session
from check_panel_trace_reset_luts import check as luts
from check_panel_trace_ram_methodology import check as ram
p=Path(sys.argv[1]);route=hashlib.sha256((p/'route.dcp').read_bytes()).hexdigest()
assert route=='dad51d5a5f63f4b74bcfab32456405f0c9a40ceac193bcbad4162f22e0b62c8a'
for item in json.loads((p/'artifact_verification.json').read_text()):
 f=p/item['file'] if item['file']=='route.dcp' else p/'reports'/item['file']
 assert hashlib.sha256(f.read_bytes()).hexdigest()==item['sha256'],str(f)
subprocess.run([sys.executable,str(Path(__file__).with_name('check_panel_trace_physical.py')),str(p/'reports')],check=True,capture_output=True)
ramrows=__import__('csv').DictReader((p/'ram-route-audit/ram_control_paths.tsv').open(),delimiter='\t')
ramrows=list(ramrows);assert ramrows and all(r['primitive'] not in ('FDCE','FDPE') for r in ramrows)
drc=(p/'reports/route_drc.rpt').read_text();assert 'Critical Warning' not in drc and '| Error' not in drc
assert 'REQP-1839' not in drc
result=dict(status='PASS_EXACT_KD08_OFFLINE_REPORT_GATES',route_sha256=route,graph=graph(p),resets=resets(p),session=session(p),reset_luts=luts(p),ram_performance=ram(p),physical=json.loads((p/'reports/cdc_physical.json').read_text()),raw_findings_retained=True,scope='Report/connectivity/functional simulation evidence supports bounded diagnostic testing. LUTAR asynchronous glitch/analog MTBF limitations retained; bitgen requires final DRC. No hardware or original packet-loss fix claim.')
(p/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
