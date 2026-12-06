"""Pure bounded phase reservations; native35s/privateACK10s unchanged.
No scheduling guarantee: live backend must enforce every returned deadline.
"""
from kd09_sustained_contract import integer
FINAL_NS = 3900000000
PROBE_NS = 750000000
ACK_RESERVE_NS = 300000000
GUARD_NS = 9000000000

def owner(owned, observed_owner, attached):
    integer(owned)
    integer(observed_owner)
    if not owned or owned != observed_owner or attached is not True:
        raise ValueError('Actual attached owner required')

def generation(now_ns, deadline_ns, *, owned, observed_owner, attached, baseline_settled):
    integer(now_ns)
    integer(deadline_ns)
    owner(owned, observed_owner, attached)
    required = 12000000000 + 1000000000 + 300000000
    if baseline_settled is not True or now_ns + required > deadline_ns:
        raise ValueError('Unsettled baseline or insufficient RX budget')
    return dict(generator_deadline_ns=now_ns + 12000000000, drain_deadline_ns=deadline_ns - 300000000)

def post_pressure(now_ns, deadline_ns, *, owned, observed_owner, attached, stage):
    integer(now_ns)
    integer(deadline_ns)
    owner(owned, observed_owner, attached)
    if stage != 'FINISHED_ATTACHED' or now_ns < deadline_ns:
        raise ValueError('Actual native FINISHED required')
    required = FINAL_NS + PROBE_NS + FINAL_NS + ACK_RESERVE_NS
    if now_ns + required > deadline_ns + GUARD_NS:
        raise ValueError('Insufficient final/recovery/ACK reserve')
    return dict(pressure_capture_deadline_ns=now_ns + FINAL_NS, recovery_probe_deadline_ns=now_ns + FINAL_NS + PROBE_NS, recovery_capture_deadline_ns=now_ns + FINAL_NS + PROBE_NS + FINAL_NS, private_ack_deadline_ns=deadline_ns + GUARD_NS - ACK_RESERVE_NS, scope='Enforce actual phase clocks, unchanged owner, raw recovery-only interval and native ACK; not hardware admission')
