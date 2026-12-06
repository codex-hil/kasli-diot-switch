#!/usr/bin/env python3
"""Replay frozen host source pins and executed test-result markers, no device I/O."""
import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'evidence/kd09-host-capture-v1-2026-10-26'
for name,digest in json.loads((out/'inputs.json').read_text()).items():
 assert hashlib.sha256((out/'source'/name).read_bytes()).hexdigest()==digest,name
for name,marker in [('window-test.txt','PASS KD09'),('pty-test.txt','PASS KD09 actual child/PTY'),('legacy-deployment.txt','PASS legacy deployment'),('cli-guards.txt','PASS six')]:
 assert marker in (out/name).read_text(),name
legacy=(out/'legacy-regression.txt').read_text();assert legacy.count('test_')==7 and 'Traceback' not in legacy
capacity=json.loads((out/'analytic-budget.json').read_text());assert capacity['kind']=='ANALYTIC_CAPACITY_ONLY_NOT_HARDWARE_MEASUREMENT' and capacity['completes_before_next_period'] and capacity['nominal_capture_margin_s']>0 and capacity['os_scheduling_guaranteed'] is False
report=json.loads((out/'result.json').read_text());assert report['hardware_access'] is False and report['pty_modes']==6 and report['legacy_scripts']==7
print(report['status'])
