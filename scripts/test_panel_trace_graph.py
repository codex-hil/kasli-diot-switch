#!/usr/bin/env python3
import csv,json,tempfile
from pathlib import Path
from check_panel_trace_graph import check
p=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25'
result=check(p)
with tempfile.TemporaryDirectory() as d:
    q=Path(d);(q/'trace-graph-v2').mkdir();(q/'reports').mkdir()
    for name in ('source_manifest.json','artifact_verification.json'):(q/name).symlink_to(p/name)
    graph=list(csv.DictReader((p/'trace-graph-v2/graph.tsv').open(),delimiter='\t'))
    raw=json.loads((p/'reports/cdc_review.json').read_text())
    for mode in ('payload_source','destination_clock','enable_equation','missing_cdc_path'):
        rows=[dict(r) for r in graph];review=json.loads(json.dumps(raw))
        if mode=='missing_cdc_path':
            i=next(i for i,r in enumerate(review['paths']) if r['id']=='CDC-15' and r['review']=='UNREVIEWED');review['paths'].pop(i)
        else:
            row=next(r for r in rows if r['cell']=='switch_system/g[0].progress_enabled.bank/mailbox/data_reg[0]' and r['pin']==('CE' if mode=='enable_equation' else 'D'))
            row[{'payload_source':'startpoints','destination_clock':'clock','enable_equation':'driver_INIT'}[mode]]='CORRUPTED'
        with (q/'trace-graph-v2/graph.tsv').open('w') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t');w.writeheader();w.writerows(rows)
        (q/'reports/cdc_review.json').write_text(json.dumps(review))
        try:check(q)
        except AssertionError:pass
        else:raise AssertionError('Accepted '+mode)
print(json.dumps(dict(positive=result,negative_controls=4,status='PASS_PARTIAL_GRAPH_CHECKS'),indent=2))
