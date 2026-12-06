"""Lane periods from qualified kd11diagnostic0..7 clocks:8..15ns.
The two generated PLLs use1GHz VCO /8..15; do not assume common125MHz.
Source: evidence/kd11-shared-admin-cdc-v2-20261125/reports/clocks.rpt.
"""
LANE_PERIOD_NS=tuple(range(8,16))
def duration_ns(count,period,lane):
 if any(type(x) is not int for x in (count,period,lane)) or not 1<=count<=1000000 or not 1<=period<=0xffffffff or not 0<=lane<8:raise ValueError('Invalid native generator duration fields')
 if count*period>2000000000:raise ValueError('Native cycle admission exceeded')
 return count*period*LANE_PERIOD_NS[lane]
def require_capture_tail(count,period,lane,now_ns,end_ns,tail_ns=100000000):
 if type(now_ns) is not int or type(end_ns) is not int or not 0<=now_ns<end_ns or tail_ns<100000000:raise ValueError('Invalid capture budget')
 if now_ns+duration_ns(count,period,lane)+tail_ns>end_ns:raise ValueError('Insufficient native capture tail for actual lane clock')
 return True
