#!/usr/bin/env python3
"""Classify critical CDC paths for review; never waives or admits a finding."""
import argparse
import hashlib
import json
import re
from pathlib import Path

def review(report):
    text=report.read_text();source_clock=destination_clock=None;paths=[]
    for line in text.splitlines():
        if line.startswith('Source Clock: '):source_clock=line.split(': ',1)[1]
        if line.startswith('Destination Clock: '):destination_clock=line.split(': ',1)[1]
        m=re.match(r'^\s*\d+\s+(CDC-\d+)\s+Critical\s+',line)
        if not m:continue
        columns=re.split(r'\s{2,}',line.strip())
        if len(columns)<8:raise ValueError('unrecognized CDC detail row')
        source,destination=columns[-2:]
        category='unclassified'
        if m[1]=='CDC-11' and 'link_tx' in source:
            category='link_status_multiple_synchronizers_check_observation_only'
        elif m[1]=='CDC-10' and destination.endswith(('/PRE','/CLR')):
            category='async_reset_assert_release_recovery_and_fanout_review'
        paths.append(dict(rule=m[1],source_clock=source_clock,destination_clock=destination_clock,
                          source=source,destination=destination,category=category,waived=False))
    expected=sum(int(x) for x in re.findall(r'^CDC-\d+\s+Critical\s+(\d+)',text,re.M))
    if len(paths)!=expected:raise ValueError('critical summary/detail mismatch')
    counts={category:sum(p['category']==category for p in paths) for category in sorted({p['category'] for p in paths})}
    return dict(status='CLASSIFIED_NOT_WAIVED_OR_HARDWARE_QUALIFIED',report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),critical_count=len(paths),categories=counts,paths=paths)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('report',type=Path);a=p.parse_args();print(json.dumps(review(a.report),indent=2))
