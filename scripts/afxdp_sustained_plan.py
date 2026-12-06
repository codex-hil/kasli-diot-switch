"""Closed ten-second candidate contract; explicitly selected by the group adapter."""
PROFILE='max-80k-10s'
def sustained_plan(profile=PROFILE):
 if profile!=PROFILE:raise ValueError('Only reviewed sustained profile admitted')
 return dict(profile=PROFILE,count=800000,size=1514,pps=80000,nominal_generation_s=10,
             receive_ms=35000,baseline_windows=4,baseline_capture_s=3,
             baseline_overhead_allowance_s=2,generator_command_timeout_s=12,
             drain_reserve_s=1,final_snapshot_s=9,private_ack_timeout_s=10,
             source_count=3,total_unique=2400000,sequence_bitmap_bytes=100001,
             estimated_wire_occupancy_bps=984320000,
             scope='Offline candidate; no physical continuous-load or calibrated wire-rate proof')
def admit_generation(deadlines,now_ns,profile=PROFILE):
 plan=sustained_plan(profile)
 if type(now_ns) is not int or now_ns<0 or len(deadlines)!=3 or any(type(d) is not int for d in deadlines):raise ValueError('Three actual integer RX deadlines required')
 reserve=plan['generator_command_timeout_s']+plan['drain_reserve_s']
 remaining=min(deadlines)-now_ns
 if remaining<reserve*1_000_000_000:raise ValueError('Insufficient actual remaining RX for whole command plus drain')
 return dict(command_timeout_s=plan['generator_command_timeout_s'],drain_reserve_s=plan['drain_reserve_s'],remaining_ns=remaining)

SUSTAINED_PAIRS=(('enp23s0','enp21s0'),('enp21s0','enp25s0'),('enp25s0','enp23s0'))
def sustained_values():
 p=sustained_plan();return {k:p[k] for k in ('count','size','pps')}
