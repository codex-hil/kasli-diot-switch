#!/usr/bin/env python3
"""Validate exact FIFO Gray group coverage and reviewed physical budgets."""
import argparse
import hashlib
import json
import re
from pathlib import Path

def audit(path, expected_file):
    expected=expected_file.read_text().splitlines()
    if len(expected)!=47 or len(set(expected))!=47:raise ValueError('expected manifest must contain47uniquegroups')
    rows=path.read_text().splitlines()
    if not rows or rows[0]!='GRAY_GROUPS 47':raise ValueError('Gray group count')
    groups={}
    for row in rows[1:]:
        m=re.fullmatch(r'GROUP (\S+) SOURCE_BITS (\d+) ENDPOINTS (\d+) MIN_PERIOD_NS ([\d.]+) MAX_DELAY_NS ([\d.]+) SKEW_NS ([\d.]+)',row)
        if not m:raise ValueError('unknown Gray audit format')
        name=m[1];source,endpoints=int(m[2]),int(m[3]);period,delay,skew=map(float,m.group(4,5,6))
        if name in groups or name not in expected:raise ValueError('duplicate/unexpected Gray group')
        if source<=0 or endpoints<=0 or delay!=5.0 or skew!=4.0 or period<=delay:raise ValueError('invalid Gray physical budget or source period')
        groups[name]=dict(source_bits=source,endpoints=endpoints,min_source_period_ns=period,max_delay_ns=delay,skew_ns=skew)
    if set(groups)!=set(expected):raise ValueError('missing Gray groups')
    return dict(status='PASS_EXACT_47_GRAY_GROUP_PHYSICAL_BOUNDS_NOT_TIMING_OR_HARDWARE',
                source_bits=sum(x['source_bits'] for x in groups.values()),endpoints=sum(x['endpoints'] for x in groups.values()),
                minimum_source_period_ns=min(x['min_source_period_ns'] for x in groups.values()),
                groups=groups,audit_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),hardware_admitted=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('audit_file',type=Path);p.add_argument('--expected',type=Path,required=True);a=p.parse_args();print(json.dumps(audit(a.audit_file,a.expected),indent=2))
