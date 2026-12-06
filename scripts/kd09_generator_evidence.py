"""Validate actual pktgen runtime from archived kernel text, not Python wall time."""
import re
from afxdp_background_review import generator_check
from kd09_sustained_contract import plan,integer

def normalize(p,record,*,command_started_ns,command_ended_ns):
 if p!=plan(p.get('profile'),reviewed_1s=True):raise ValueError('Closed plan required')
 for n in (command_started_ns,command_ended_ns):integer(n)
 generator_check(record,p['source'],p['destination'],p['count'],p['size'],p['requested_pps'])
 text=record['generator_result']
 # Linux pktgen reports total(elapsed) approximately equals busy+idle (separately rounded) microseconds. Require exact
 # syntax and one successful result; command setup/cleanup time is separate.
 matches=re.findall(r'^Result: OK: (\d+)\(c(\d+)\+d(\d+)\) usec, (\d+) \((\d+)byte,0frags\)$',text,re.M)
 if len(matches)!=1:raise ValueError('Unambiguous kernel runtime required')
 total,busy,idle,count,size=map(int,matches[0])
 elapsed=total*1000
 if not total or abs(total-busy-idle)>2 or count!=p['count'] or size!=p['size']:raise ValueError('Kernel runtime/count inconsistent')
 if not p['nominal_offered_ns']*95//100<=elapsed<=p['nominal_offered_ns']+2_000_000_000:raise ValueError('Actual offered duration outside profile')
 if not elapsed<=command_ended_ns-command_started_ns<=p['nominal_offered_ns']+2_000_000_000:raise ValueError('Command/runtime deadline mismatch')
 return dict(count=count,size=size,requested_pps=p['requested_pps'],sent=count,started_ns=0,ended_ns=elapsed,timing_basis='kernel pktgen elapsed usec; synthetic origin0, not absolute wire timestamp',command_started_ns=command_started_ns,command_ended_ns=command_ended_ns)
