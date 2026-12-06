"""Analytic capacity budget, not a hardware/OS scheduling measurement.

Worst serialized acquisition: RX aggregate + TX +3TXprogress +8trace row
requests +3RXspacing =16bounded poller intervals. Wrapper FSM overhead is
conservatively bounded by10000SYS cycles. Runtime native deadlines stay authoritative.
"""
def budget(sys_hz=125_000_000,timeout_cycles=1_250_000,period_s=1.0,baud=115200,capture_s=3.0):
    if min(sys_hz,timeout_cycles,period_s,baud,capture_s)<=0:raise ValueError('Positive configuration required')
    acquisition=16*(timeout_cycles+4)/sys_hz+10000/sys_hz
    wire=1371*10/baud
    return dict(kind='ANALYTIC_CAPACITY_ONLY_NOT_HARDWARE_MEASUREMENT',packet_bytes=1371,
                acquisition_bound_s=acquisition,nominal_uart_s=wire,
                completes_before_next_period=acquisition+wire<period_s,
                two_packet_window_with_nominal_poll_s=2*period_s+acquisition+wire+.02,
                nominal_capture_margin_s=capture_s-(2*period_s+acquisition+wire+.02),
                native_deadline_changed=False,os_scheduling_guaranteed=False)
if __name__=='__main__':
    import json
    value=budget();assert value['completes_before_next_period'] and value['nominal_capture_margin_s']>0
    print(json.dumps(value,indent=2))
