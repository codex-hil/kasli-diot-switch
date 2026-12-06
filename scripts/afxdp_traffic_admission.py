#!/usr/bin/env python3
"""Offline-verifiable bounds for a first single-stream AF_XDP traffic trial."""
NICS={'enp21s0','enp23s0','enp25s0'}
def validate_trial(src,dst,count,size,pps,profile=None):
    if src not in NICS or dst not in NICS or src==dst:raise ValueError('Dedicated distinct NICs required')
    if profile is not None:
        from afxdp_load_profiles import profile_values
        if any(type(v) is not int for v in (count,size,pps)) or dict(count=count,size=size,pps=pps)!=profile_values(profile):raise ValueError('Profile parameters mismatch')
        return
    if type(count) is not int or not 1<=count<=1000:raise ValueError('First trial count1..1000')
    if size not in (60,512,1514) or pps!=1000:raise ValueError('First trial fixed1000pps and supported size')
def admit(notice,*,dst,source_mac,count,size,now_ns,queue=2):
    expected=dict(status='READY_FOR_BOUNDED_TRAFFIC',interface=dst,queue=queue,source_mac=source_mac,expected=count,size=size)
    if any(notice.get(k)!=v for k,v in expected.items()):raise ValueError('Readiness tuple mismatch')
    issued=notice.get('monotonic_ns');end=notice.get('receive_deadline_ns')
    if type(issued) is not int or type(end) is not int:raise ValueError('Missing integer deadlines')
    if not 0<=now_ns-issued<=250_000_000:raise ValueError('Stale/future readiness notice')
    # Reserve 3s for bounded setup/generation and 1s for draining.
    if end-now_ns<4_000_000_000:raise ValueError('Insufficient receive window')
    return True
