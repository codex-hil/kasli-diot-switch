"""Closed single-source generator tuple; not hardware admission."""
PROFILE='kd09-single-800k-80k-10s'
def validate(src,dst,count,size,pps,mode):
 if (src,dst,mode)!=('enp23s0','enp21s0','single') or any(type(v) is not int for v in (count,size,pps)) or (count,size,pps)!=(800000,1514,80000):
  raise ValueError('Closed KD09800k/1514/80k single-source tuple required')
 return dict(profile=PROFILE,source=src,destination=dst,count=count,size=size,requested_pps=pps,nominal_offered_ns=10000000000)
