"""Pure KD05 wire-packet admission for the closed three-panel-port fan-in plan.

No hardware I/O. Requires all links up, successful complete RX/TX publication,
zero latched ingress first-fault and zero overflow on administratively idle CPU.
"""
from decode_panel_rx_tx import decode
from afxdp_fanin_contract import RX_ERRORS,validate_snapshot,validated_rx_delta,snapshot_check

def snapshot(packet):
    if not isinstance(packet,bytes):raise ValueError('Raw immutable KD05 packet required')
    r=decode(packet)
    if not r['valid'] or r['error'] or r['error_source'] or r['link_mask']!=7:
        raise ValueError('Complete healthy three-port KD05 publication required')
    if r['tx_overflow'][3]!=0:raise ValueError('Disabled CPU has TX overflow history')
    result={'version':5,'sequence':r['sequence'],'link_mask':r['link_mask'],
        'rx':{'kind':'lifetime64','valid':True,
            'generations':[b['generation'] for b in r['banks']],
            'frames':[b['counters']['checked_eof'] for b in r['banks']],
            'errors':[{n:b['counters'][n] for n in RX_ERRORS} for b in r['banks']],
            'first_fault':[b['first_fault_raw'] for b in r['banks']]},
        'tx_overflow':{'kind':'lifetime64','valid':True,'generation':r['tx_generation'],'values':r['tx_overflow'][:3]},
        'cpu_tx_overflow':r['tx_overflow'][3]}
    validate_snapshot(result)
    return result

def window(packets):
    if not isinstance(packets,list) or len(packets)<2:raise ValueError('Two fresh raw packets required')
    records=[snapshot(p) for p in packets]
    for a,b in zip(records,records[1:]):
        if ((b['sequence']-a['sequence'])&255)!=1:raise ValueError('UART sequence gap')
        validated_rx_delta(a,b);snapshot_check(a,b)
    return records
