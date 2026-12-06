"""Finite generator command envelopes inside the unchanged RX window."""
def generator_budget(mode,deadlines,now_ns):
 if mode not in ('duplex','cycle'):raise ValueError('Known topology required')
 if type(now_ns) is not int or now_ns<0 or len(deadlines)!=(3 if mode=='cycle' else 2) or any(type(d) is not int for d in deadlines):raise ValueError('Actual integer RX deadlines required')
 seconds=3 if mode=='cycle' else 2
 margin=min(deadlines)-now_ns
 if margin<(seconds+1)*1_000_000_000:raise ValueError('Insufficient actual RX margin for generator plus drain')
 return dict(command_timeout_s=seconds,drain_reserve_s=1,checked_monotonic_ns=now_ns,earliest_receive_deadline_ns=min(deadlines),remaining_ns=margin,scope='Whole owned command including setup/result reads/cleanup; timeout still fatal')
