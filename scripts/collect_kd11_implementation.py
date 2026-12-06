#!/usr/bin/env python3
"""Review completed KD11 implementation; completion alone is never admission."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from check_resources import check
from audit_kd11_mailbox_bounds import audit
from audit_kd11_gray_bounds import audit as audit_gray

def review(root, require_bounds_audit=False, require_gray_bounds=False):
    reports=root/'reports'
    bounds=None
    if require_bounds_audit:
        path=root/'mailbox-bounds.txt'
        if not path.exists():path=reports/'mailbox-bounds.txt'
        bounds=audit(path)
    gray_bounds=None
    if require_gray_bounds:
        path=root/'gray-bounds.txt'
        if not path.exists():path=reports/'gray-bounds.txt'
        gray_bounds=audit_gray(path,root/'source/scripts/expected_gray_groups.txt')
    required=['route_timing.rpt','route_drc.rpt','cdc_details.rpt','bus_skew.rpt','route_utilization.rpt']
    if any(not (reports/name).is_file() for name in required):
        raise ValueError('incomplete implementation reports')
    log=(root/'launcher.txt').read_text()
    if (root/'exit.txt').read_text().strip()!='0' or 'KD11_ROUTE_COMPLETE_NOT_TIMING_OR_HARDWARE_SIGNOFF' not in log:
        raise ValueError('implementation did not complete')
    timing=(reports/'route_timing.rpt').read_text()
    row=re.search(r'^\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+(\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+(\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+(\d+)\s*$',timing,re.M)
    if not row:raise ValueError('missing timing summary')
    metrics=dict(wns_ns=float(row[1]),tns_ns=float(row[2]),setup_failing=int(row[3]),whs_ns=float(row[5]),ths_ns=float(row[6]),hold_failing=int(row[7]),wpws_ns=float(row[9]),pulse_failing=int(row[11]))
    critical={ident:int(count) for ident,count in re.findall(r'^(CDC-\d+)\s+Critical\s+(\d+)',(reports/'cdc_details.rpt').read_text(),re.M)}
    drc=(reports/'route_drc.rpt').read_text()
    drc_blocking=[line.strip() for line in drc.splitlines() if re.match(r'^\|\s*[A-Z0-9-]+\s*\|\s*(Error|Critical Warning)\s*\|',line)]
    resources=check(reports/'route_utilization.rpt',True)
    counts=re.findall(r'^KD11_MAILBOX_BUNDLES (\d+)\s*$',log,re.M)
    if len(counts)!=1:raise ValueError('missing or ambiguous mailbox coverage marker')
    bundle_count=int(counts[0])
    reasons=[]
    if bundle_count!=18:reasons.append('coherent mailbox constraint coverage incomplete')
    if metrics['wns_ns']<0 or metrics['setup_failing']:reasons.append('setup timing failed')
    if metrics['whs_ns']<0 or metrics['hold_failing']:reasons.append('hold timing failed')
    if metrics['wpws_ns']<0 or metrics['pulse_failing']:reasons.append('pulse timing failed')
    if critical:reasons.append('critical CDC findings require review')
    if drc_blocking:reasons.append('blocking DRC findings')
    if not resources['resource_limits_met']:reasons.append('physical resource limits failed')
    skew_failed='VIOLATED' in (reports/'bus_skew.rpt').read_text()
    if skew_failed:reasons.append('bus skew failed')
    return dict(status='REFUSED' if reasons else 'REPORT_GATES_CLEAR_MANUAL_CDC_REVIEW_STILL_REQUIRED',
                reasons=reasons,bounds_audit=bounds,gray_bounds_audit=gray_bounds,mailbox_bundle_count=bundle_count,timing=metrics,critical_cdc=critical,drc_blocking=drc_blocking,
                bus_skew_failed=skew_failed,resource_limits_met=resources['resource_limits_met'],
                hardware_admitted=False,report_sha256={name:hashlib.sha256((reports/name).read_bytes()).hexdigest() for name in required})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--reference',type=Path);p.add_argument('--require-bounds-audit',action='store_true');p.add_argument('--require-gray-bounds',action='store_true');a=p.parse_args()
    result=review(a.directory,a.require_bounds_audit,a.require_gray_bounds)
    if a.reference:
        old=review(a.reference)
        result['timing_delta_vs_reference']={name:result['timing'][name]-old['timing'][name] for name in ('wns_ns','tns_ns','whs_ns','ths_ns','setup_failing','hold_failing')}
    print(json.dumps(result,indent=2))
