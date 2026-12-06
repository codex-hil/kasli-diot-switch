#!/usr/bin/env python3
"""Check scoped replication receipts; never admits hardware or timing."""
import argparse
import json
import re
from pathlib import Path

def parse(path):
    cells={}; current=None
    for line in path.read_text().splitlines():
        m=re.fullmatch(r'CELL (\S+) REF (\S+) ASYNC_REG (.*?) DONT_TOUCH (.*?) LOC (.*)',line)
        if m:
            current=m[1]
            if current in cells:raise ValueError('duplicate cell')
            cells[current]=dict(ref=m[2],async_reg=m[3],dont_touch=m[4],loc=m[5],pins={})
            continue
        m=re.fullmatch(r'PIN (\S+) NET (\S+)',line)
        if not m or current is None or not m[1].startswith(current+'/'):raise ValueError('invalid receipt row')
        pin=m[1].rsplit('/',1)[1]
        if pin in cells[current]['pins']:raise ValueError('duplicate pin')
        cells[current]['pins'][pin]=m[2]
    return cells

def truth(value):
    if value.lower() in ('1','true','yes','on'):return True
    if value.lower() in ('','0','false','no','off'):return False
    raise ValueError('unknown boolean property')

def audit(before,after):
    baseline=parse(before);candidate=parse(after)
    owners=[f'kd11_diagnostic_system/fabric/endpoints/lanes[{p}].release_pipe_reg[1]' for p in range(8)]
    if set(baseline)!=set(owners):raise ValueError('baseline must contain exact eight reset drivers')
    for cell in baseline.values():
        control={'FDPE':'PRE','FDCE':'CLR'}.get(cell['ref'])
        if control is None or set(cell['pins'])!={'D','C','CE',control}:raise ValueError('incomplete or unknown baseline primitive inputs')
    groups={owner:[] for owner in owners}
    for name,cell in candidate.items():
        matches=[owner for owner in owners if name==owner or name.startswith(owner+'_')]
        if len(matches)!=1:raise ValueError('unknown replica owner')
        owner=matches[0];old=baseline[owner]
        if cell['ref']!=old['ref'] or cell['pins']!=old['pins']:raise ValueError('replica primitive or input connectivity changed')
        if truth(cell['async_reg'])!=truth(old['async_reg']) or truth(cell['dont_touch'])!=truth(old['dont_touch']):raise ValueError('replica protective attributes changed')
        if not truth(old['async_reg']):raise ValueError('baseline is not ASYNC_REG')
        groups[owner].append(name)
    if any(not names for names in groups.values()):raise ValueError('missing lane reset driver')
    added=len(candidate)-len(baseline)
    return dict(status='SCOPED_RECEIPTS_MATCH_REPLICAS_PRESENT_NOT_SIGNOFF' if added>0 else 'NO_REPLICATION_NOT_A_TIMING_FIX',
                baseline_cells=len(baseline),candidate_cells=len(candidate),additional_cells=added,groups=groups,
                hardware_admitted=False,timing_qualified=False,
                scope='named-prefix driver receipts only; not whole-netlist equivalence, placement/CDC or routed timing proof')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('before',type=Path);p.add_argument('after',type=Path);args=p.parse_args()
    print(json.dumps(audit(args.before,args.after),indent=2))
