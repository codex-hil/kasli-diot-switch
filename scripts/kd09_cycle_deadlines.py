"""Pure KD09 cycle deadline gate; no hardware authorization or legacy changes."""
NICS=frozenset(('enp21s0','enp23s0','enp25s0'))
MAX_SKEW_NS=1_000_000_000
FINAL_BUDGET_NS=6_000_000_000
ACK_GUARD_NS=9_000_000_000
RESERVE_NS=300_000_000

def deadlines(ends):
 if not isinstance(ends,dict) or set(ends)!=NICS or any(type(v) is not int or not 0<v<2**64 for v in ends.values()):raise ValueError('Three exact actual RX deadlines required')
 earliest,latest=min(ends.values()),max(ends.values())
 if latest-earliest>MAX_SKEW_NS:raise ValueError('Receiver deadline skew exceeds1s')
 return earliest,latest

def admit(ends,now_ns,owners):
 first,last=deadlines(ends)
 if type(now_ns) is not int or now_ns<0:raise ValueError('Actual monotonic time required')
 if not isinstance(owners,dict) or set(owners)!=NICS or any(type(v) is not int or not 0<v<=0xffffffff for v in owners.values()) or len(set(owners.values()))!=3:raise ValueError('Three distinct observed owners required')
 # Full12s generator command +1s drain +300ms reserve before earliest RX end.
 if now_ns+13_300_000_000>first:raise ValueError('Insufficient common receive budget')
 # Shared final capture after latest RX end, before earliest native ACK limit.
 if last+FINAL_BUDGET_NS+RESERVE_NS>first+ACK_GUARD_NS:raise ValueError('Final/ACK budget unavailable')
 return dict(status='OFFLINE_CYCLE_DEADLINES_ADMITTED_NOT_HW_AUTHORIZATION',generator_timeout_ns=12_000_000_000,latest_generator_end_ns=first-1_300_000_000,final_timeout_ns=FINAL_BUDGET_NS,latest_ack_ns=first+ACK_GUARD_NS,receive_deadlines=dict(ends),owners=dict(owners))

def admit_final(receipt,now_ns,observed_owners):
 if receipt!=admit(receipt['receive_deadlines'],min(receipt['receive_deadlines'].values())-13_300_000_000,receipt['owners']):raise ValueError('Changed deadline receipt')
 first,last=deadlines(receipt['receive_deadlines'])
 if type(now_ns) is not int or not last<=now_ns or now_ns+FINAL_BUDGET_NS+RESERVE_NS>first+ACK_GUARD_NS or observed_owners!=receipt['owners']:raise ValueError('Final capture owner/time admission failed')
 return receipt['latest_ack_ns']
