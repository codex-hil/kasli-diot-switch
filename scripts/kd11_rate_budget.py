"""Necessary offered-rate gate; no queue, wire-rate or hardware qualification.
Qualified lane clocks have periods8..15ns. Virtual ports transfer one byte/cycle;
physical output ceiling is1Gbit/s. Generator periods are clock-cycle settings.
"""
from fractions import Fraction
from math import ceil
from kd11_lane_time import LANE_PERIOD_NS

def rate_budget(sources,analyzer,period,size=1514):
 if type(analyzer) is not int or not 0<=analyzer<8:raise ValueError('Invalid analyzer lane')
 if type(sources) not in (list,tuple) or len(sources)!=7 or any(type(i) is not int or not 0<=i<8 for i in sources) or len(set(sources))!=7 or set(sources)!=(set(range(8))-{analyzer}):raise ValueError('Require seven distinct sources excluding analyzer')
 if type(period) is not int or type(size) is not int or size not in (60,512,1514) or not size+24<=period<=0xffffffff:raise ValueError('Invalid frame or generator period')
 # 8preamble +4FCS +12IFG. This is configured simultaneous offered demand,
 # conservatively ignoring extra generator admission/period boundary cycles.
 wire_bits=(size+24)*8
 packets_per_cycle=sum((Fraction(10**9,LANE_PERIOD_NS[i]) for i in sources),Fraction())
 offered=packets_per_cycle*wire_bits/period
 virtual_ceiling=Fraction(8*10**9,LANE_PERIOD_NS[analyzer])
 ceiling=min(Fraction(10**9),virtual_ceiling)
 return dict(analyzer=analyzer,sources=list(sources),period_cycles=period,frame_bytes=size,
  offered_wire_bits_s=float(offered),virtual_byte_clock_ceiling_bits_s=float(virtual_ceiling),
  physical_output_ceiling_bits_s=10**9,necessary_ceiling_bits_s=float(ceiling),
  utilization=float(offered/ceiling),minimum_period_cycles=ceil(packets_per_cycle*wire_bits/ceiling),
  within_byte_clock_budget=offered<=ceiling,
  scope='Necessary configured simultaneous offered-rate bound only; not sufficient for burst queues, measured wire rate, exact source phases or hardware admission')

def require_rate_budget(case):
 result=rate_budget(case['sources'],case['analyzer'],case['period'],case.get('size',1514))
 if not result['within_byte_clock_budget']:raise ValueError('Offered demand exceeds output byte-clock ceiling; deliberate overload requires separate diagnostic scope')
 return result
