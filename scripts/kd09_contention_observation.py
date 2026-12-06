"""Raw whole-window replay for contention/recovery, no device operations."""
from afxdp_fanin_live import raw_window
from kd09_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import validated_rx_delta,snapshot_check
from afxdp_trial_checks import nic_delta

NICS={'enp21s0':5,'enp23s0':7,'enp25s0':9}

def interval(before,after):
    a=raw_window(before,9);z=raw_window(after,9)
    # Whole windows are replayed before using last coherent snapshots.
    for frames in (a,z):
        for first,last in zip(frames,frames[1:]):
            d=diagnostics_delta(first,last)
            if any(r['counter_deltas'][k] for r in d['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles')):
                raise ValueError('Transition within complete capture')
    b,e=snapshot(a[-1]),snapshot(z[-1])
    rx=validated_rx_delta(b,e);tx=snapshot_check(b,e);d=diagnostics_delta(a[-1],z[-1])
    if any(r['counter_deltas'][k] for r in d['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles')):
        raise ValueError('Link/reset/inactive inside attached interval')
    return dict(rx_delta=rx,tx_delta=tx,link_reset_clean=True)

def nics(before,after,owner):
    if type(owner) is not int or not 0<owner<=0xffffffff or not isinstance(before,dict) or not isinstance(after,dict) or set(before)!=set(NICS) or set(after)!=set(NICS):
        raise ValueError('Exact three NIC identities/owner required')
    result={}
    for name,index in NICS.items():
        a,z=before[name],after[name]
        for row in (a,z):
            if type(row.get('ifindex')) is not int or row['ifindex']!=index or type(row.get('owned')) is not int or row['owned']!=(owner if name=='enp21s0' else 0) or type(row.get('monotonic_ns')) is not int:
                raise ValueError('Unexpected attached NIC owner/identity')
            stats=row.get('stats')
            if not isinstance(stats,dict) or not {'rx_errors','rx_missed_errors','tx_errors'}<=set(stats) or any(type(v) is not int or v<0 for v in stats.values()):
                raise ValueError('Invalid NIC counter schema')
        if not 0<=a['monotonic_ns']<z['monotonic_ns']:raise ValueError('Stale NIC observations')
        result[name]=nic_delta(a['stats'],z['stats'])
    return result

def recovery(before,after):
    r=interval(before,after)
    if r['rx_delta']!=[0,1,1] or any(r['tx_delta']):
        raise ValueError('Recovery-only interval must contain exactly one frame/source and no drops')
    return dict(status='PASS_RAW_RECOVERY_INTERVAL_ONLY',**r,
                scope='Requires separately matched probe bytes/times/owner/native result and fixture restoration')
