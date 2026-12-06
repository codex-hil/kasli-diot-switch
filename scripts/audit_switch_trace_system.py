#!/usr/bin/env python3
"""Replay actual whole-switch Wishbone trace words, never physical signoff."""
from pathlib import Path
import json
from decode_fifo_trace import bulk
p=Path(__file__).resolve().parents[1]/'evidence/switch-trace-wishbone-2026-10-25'
text=(p/'dell.txt').read_text()
for marker in ('All tests completed.','PASS selected core trace allrows viaWishbone device8; window isolation and global reset','PASS full switch TX progress Wishbone'):
 assert marker in text,marker
assert '(assertion failure)' not in text
rows=[]
for line in text.splitlines():
 if 'WB_TRACE_REPLY ' in line:
  binary=line.split('WB_TRACE_REPLY ')[1];assert len(binary)==448 and set(binary)<=set('01')
  value=int(binary,2);rows.append([(value>>(32*i))&0xffffffff for i in range(14)])
result=bulk(rows);assert any(r['event']&16 and r['pending']>r['free'] for r in result['rows'])
(p/'wishbone-replies.json').write_text(json.dumps(rows,indent=2)+'\n')
(p/'decoded.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS whole-switch Wishbone host replay',len(rows),'rows, session',result['session'])
