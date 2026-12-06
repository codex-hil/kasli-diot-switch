#!/usr/bin/env python3
"""Check isolated recorder pin inventory; not whole-panel CDC qualification."""
import csv,sys
from pathlib import Path
rows=list(csv.DictReader(Path(sys.argv[1]).open(),delimiter='\t'))
assert rows, 'Missing RAM control inventory'
for row in rows:
    primitive=row['primitive']
    assert primitive not in ('FDCE','FDPE'),row
    if primitive=='port':
        assert row['startpoint']=='clk' or row['startpoint'].startswith('read_index['),row
assert any(row['primitive']=='FDRE' and '/WE' in row['pin'] for row in rows), 'Missing registered write control'
print(f'PASS {len(rows)} RAM control fanin rows: no async-reset FF or direct reset/event ports; isolated synthesis only')
