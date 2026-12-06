#!/usr/bin/env python3
"""Verify exact KD11 mailbox owners and unchanged physical bundle limits."""
import argparse
import hashlib
import json
import re
from pathlib import Path

def audit(path):
    text=path.read_text();lines=text.splitlines()
    if not lines or lines[0]!='MAILBOX_GROUPS 18':raise ValueError('expected18group audit header')
    prefix='kd11_diagnostic_system'
    expected={prefix+'/control/bridge/mailbox',prefix+'/control/mailbox'}
    expected.update(f'{prefix}/fabric/endpoints/lanes[{p}].{kind}' for p in range(8) for kind in ('mailbox','snapshot'))
    groups={}
    for line in lines[1:]:
        m=re.fullmatch(r'OWNER (\S+) SOURCE_BITS (\d+) ENDPOINTS (\d+) MAX_DELAY_NS ([\d.]+) SKEW_NS ([\d.]+)',line)
        if not m:raise ValueError('unknown audit format')
        owner=m[1]
        if owner in groups or owner not in expected:raise ValueError('duplicate/unexpected mailbox owner')
        source,endpoints=int(m[2]),int(m[3])
        if source<=0 or endpoints<=0 or float(m[4])!=5.0 or float(m[5])!=4.0:raise ValueError('missing endpoints or changed physical bounds')
        groups[owner]=dict(source_bits=source,endpoints=endpoints,max_delay_ns=5.0,skew_ns=4.0)
    if set(groups)!=expected:raise ValueError('missing mailbox owners')
    return dict(status='PASS_EXACT_EIGHTEEN_BOUNDED_MAILBOXES_NOT_TIMING_OR_HARDWARE',
                source_bits=sum(g['source_bits'] for g in groups.values()),
                endpoints=sum(g['endpoints'] for g in groups.values()),groups=groups,
                audit_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),hardware_admitted=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('audit_file',type=Path);a=p.parse_args();print(json.dumps(audit(a.audit_file),indent=2))
