"""Pure admission budget for a proposed pre-ACK recovery phase; no I/O.

NOT a hardware runner. Existing20s receiver/10s native ACK/9s software guard remain.
Native binaries and current pressure executor are unchanged by this module.
"""
PROBE_BUDGET_NS=750_000_000
CAPTURE_BUDGET_NS=4_000_000_000
ACK_RESERVE_NS=300_000_000
SOFTWARE_ACK_GUARD_NS=9_000_000_000

def admit(native_deadline_ns,now_ns,*,stage,owned,observed_owner,attached,probe_calibrated,complete_history):
 if any(type(x) is not int or x<0 for x in (native_deadline_ns,now_ns,owned,observed_owner)) or owned==0:raise ValueError('Exact native timestamps and owner required')
 if stage!='FINAL_CAPTURED' or attached is not True or observed_owner!=owned:raise ValueError('Attached final pressure snapshot ownership required')
 if probe_calibrated is not True or complete_history is not True:raise ValueError('Pre-baseline kernel-delivery proof and complete pressure history required')
 if now_ns<native_deadline_ns:raise ValueError('Native FINISHED must precede recovery')
 end=native_deadline_ns+SOFTWARE_ACK_GUARD_NS
 required=PROBE_BUDGET_NS+CAPTURE_BUDGET_NS+ACK_RESERVE_NS
 if now_ns+required>end:raise ValueError('Insufficient unchanged pre-ACK recovery budget')
 return dict(status='OFFLINE_RECOVERY_BUDGET_ADMITTED_NOT_HARDWARE_AUTHORIZATION',software_ack_deadline_ns=end,latest_phase_finish_ns=end-ACK_RESERVE_NS,probe_budget_ns=PROBE_BUDGET_NS,capture_budget_ns=CAPTURE_BUDGET_NS,remaining_slack_ns=end-now_ns-required)
