"""Pure DEV9 window checks. Clean transport is not a traffic/arrival-rate proof."""
from decode_panel_rx_spacing import NAMES
U64=(1<<64)-1
ACCUM=tuple(n for n in NAMES if n not in ('minimum_interval','flags'))

def schema(packets):
    for packet in packets:
        banks=packet.get('rx_spacing')
        if not isinstance(banks,list) or len(banks)!=3:return False
        for p,bank in enumerate(banks):
            if not isinstance(bank,dict) or type(bank.get('port')) is not int or bank['port']!=p:return False
            if type(bank.get('valid')) is not bool or type(bank.get('error')) is not int or not 0<=bank['error']<=4:return False
            gen=bank.get('generation');v=bank.get('values')
            if type(gen) is not int or not 0<=gen<2**32:return False
            if not bank['valid']:
                if gen!=0 or v is not None:return False
                continue
            if bank['error'] or not isinstance(v,dict) or set(v)!=set(NAMES):return False
            if any(type(x) is not int or not 0<=x<=U64 for x in v.values()) or v['flags']&~15:return False
    for a,b in zip(packets,packets[1:]):
        for x,y in zip(a['rx_spacing'],b['rx_spacing']):
            if x['valid'] and y['valid']:
                if not 0<((y['generation']-x['generation'])&0xffffffff)<2**31:return False
                if any(y['values'][n]<x['values'][n] for n in ACCUM):return False
                if x['values']['flags']&2:
                    if not y['values']['flags']&2 or y['values']['minimum_interval']>x['values']['minimum_interval']:return False
    return True

def transport(packets):
    return len(packets)>=2 and schema(packets) and all(b['valid'] for p in packets for b in p['rx_spacing'])

def clean(packets):
    """Conservative flags/counter-consistency gate; zero new pairs is still possible.

    Requires no invalidation/error/expiry delta. Native CRC/error counters and
    source proofs must separately qualify real traffic. No cross-boot identity.
    """
    if not transport(packets):return False
    for packet in packets:
        for bank in packet['rx_spacing']:
            v=bank['values'];f=v['flags']
            if f&12:return False
            if not (v['below_2000']<=v['below_3125']<=v['below_5000']<=v['below_6250']<=v['pairs']<=v['matching_eofs']<=v['raw_eofs']):return False
            if v['error_frames']>v['raw_eofs']:return False
            if not f&2:
                if v['pairs'] or v['minimum_interval']!=U64:return False
            else:
                if not v['pairs'] or not v['minimum_interval']:return False
                for bound,name in ((2000,'below_2000'),(3125,'below_3125'),(5000,'below_5000'),(6250,'below_6250')):
                    if bool(v[name])!=(v['minimum_interval']<bound):return False
    for a,b in zip(packets,packets[1:]):
        for x,y in zip(a['rx_spacing'],b['rx_spacing']):
            if any(y['values'][n]!=x['values'][n] for n in ('invalidations','timer_expiries','error_frames')):return False
    return True
