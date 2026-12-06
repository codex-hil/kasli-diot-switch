"""Explicit finite load steps; no unrestricted rate/count override."""
PROFILES={
 'sanity':(1000,60,1000),
 'min-10k':(10000,60,10000), 'mid-10k':(10000,512,10000), 'max-10k':(10000,1514,10000),
 'min-80k':(80000,60,80000), 'mid-80k':(80000,512,80000), 'max-80k':(80000,1514,80000),
 'min-50k':(50000,60,50000), 'mid-50k':(50000,512,50000), 'max-50k':(50000,1514,50000),
}
def profile_values(name):
 if name not in PROFILES:raise ValueError('Unknown approved load profile')
 count,size,pps=PROFILES[name]
 # Keep sequence bitmap, generator watchdog and physical link within bounds.
 # Frame bytes exclude FCS; add FCS4+preamble/SFD8+IFG12 for wire occupancy.
 if any(type(v) is not int for v in (count,size,pps)) or not 1<=count<=100000 or size not in (60,512,1514) or pps<=0 or count>pps or pps*(size+24)*8>1000000000:
  raise ValueError('Profile exceeds finite sequence, duration or 1GbE bounds')
 return dict(count=count,size=size,pps=pps)
