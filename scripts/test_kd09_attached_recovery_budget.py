#!/usr/bin/env python3
"""Boundary/negative timing tests only; no hardware or native receiver changes."""
from kd09_attached_recovery_budget import admit
kw=dict(stage='FINAL_CAPTURED',owned=17,observed_owner=17,attached=True,probe_calibrated=True,complete_history=True)
assert admit(20_000_000_000,23_000_000_000,**kw)['remaining_slack_ns']==950_000_000
assert admit(20_000_000_000,23_950_000_000,**kw)['remaining_slack_ns']==0
for deadline,now,over in [(20_000_000_000,23_950_000_001,{}),(20_000_000_000,19_999_999_999,{}),(True,23_000_000_000,{}),(20_000_000_000,23_000_000_000,{'stage':'ACKED'}),(20_000_000_000,23_000_000_000,{'observed_owner':18}),(20_000_000_000,23_000_000_000,{'attached':False}),(20_000_000_000,23_000_000_000,{'probe_calibrated':False}),(20_000_000_000,23_000_000_000,{'complete_history':False}),(20_000_000_000,23_000_000_000,{'owned':True})]:
 args=dict(kw,**over)
 try:admit(deadline,now,**args)
 except ValueError:pass
 else:raise AssertionError((deadline,now,over))
print('PASS pre-ACK recovery exact timing boundary and9negative gates; budget model only, NOT hardware admission')
