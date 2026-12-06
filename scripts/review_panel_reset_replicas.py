#!/usr/bin/env python3
"""Bind exact routed reset-register replication evidence to its checkpoint."""
import csv,hashlib,json,re,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'source_manifest.json').read_text())
rows=list(csv.DictReader((p/'reset-replicas-v2.tsv').open(),delimiter='\t'))
assert rows and len({x['cell'] for x in rows})==len(rows)
original=next(x for x in rows if x['cell']=='reset_request_reg')
assert original['primitive']=='FDRE' and original['INIT']=="1'b1"
assert original['C']=='sys_clk' and original['CE']=='<const1>' and original['R']=='<const0>'
signature={k:v for k,v in original.items() if k!='cell'}
for row in rows:
 assert re.fullmatch(r'reset_request_reg(?:_replica(?:_\d+)?)?',row['cell'])
 assert {k:v for k,v in row.items() if k!='cell'}==signature,row
out={'status':'PASS_IDENTICAL_RESET_REGISTER_INPUTS','source_digest':m['source_digest'],'route_dcp_sha256':hashlib.sha256((p/'route.dcp').read_bytes()).hexdigest(),'report_sha256':hashlib.sha256((p/'reset-replicas-v2.tsv').read_bytes()).hexdigest(),'equivalent_cells':[x['cell'] for x in rows],'signature':signature,'scope':'Same FDRE INIT,clock,data,enable,reset; endpoint-specific asynchronous assertion/local release review remains required'}
(p/'reset_replica_proof.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS',len(rows),'identical reset registers, checkpoint-bound evidence')
