"""Injected bounded contention lifecycle; no live adapter or HW admission.

Backend obligations: shared leases each command, exact raw/native pins, durable
start intent, raw CRC/schema/generation/NIC validation, original deadline and
private ACK, byte-exact recovery-only interval, owned-only process cleanup.
"""
from kd09_contention_long_contract import plan,grade
from kd09_contention_long_generator import normalize
from kd09_contention_long_deadlines import generation,post_pressure
from kd09_sustained_contract import integer
from afxdp_fanin_executor import CleanupUnknown

def execute(b):
    p=plan();attempted=False;ready=None
    result=dict(status='FAIL_CONTENTION',retain_leases=False,generator_parser_version=2)
    def check():
        if b.cancelled():raise RuntimeError('Contention cancelled')
    def attached():
        check()
        observed=b.owner()
        if type(observed) is not int or observed!=ready['owned']:
            raise ValueError('Native owner changed')
        return dict(owned=ready['owned'],observed_owner=observed,attached=True)
    def within(end):
        check()
        if b.now()>end:raise ValueError('Contention phase exceeded reserved deadline')
    try:
        b.preflight(p);check()
        attempted=True # partial start must also be cancelled by recorded intent
        ready=b.start(p)
        for key in ('owned','deadline_ns'):integer(ready[key])
        if not ready['owned']:raise ValueError('Missing native owner')
        baseline=b.baseline();check()
        # Backend must validate complete settled raw baseline, never tail-slice it.
        if b.validate_baseline(baseline) is not True:raise ValueError('Unqualified baseline')
        identity=attached()
        a=generation(b.now(),ready['deadline_ns'],baseline_settled=True,**identity)
        result['generation_admission']=a
        start=b.now();result['generator_started_ns']=start
        record=b.generate(p,a['generator_deadline_ns']);end=b.now();result['generator_ended_ns']=end
        within(a['generator_deadline_ns'])
        result['generators']=normalize(record,start,end)
        within(a['drain_deadline_ns']);attached()
        notice=b.wait_finished(ready['deadline_ns']);check()
        if notice!={'owned':ready['owned'],'deadline_ns':ready['deadline_ns'],'finished_attached':True}:
            raise ValueError('Actual unchanged native FINISHED receipt required')
        identity=attached()
        a=post_pressure(b.now(),ready['deadline_ns'],stage='FINISHED_ATTACHED',**identity)
        result['final_admission']=a
        pressure=b.capture('pressure',a['pressure_capture_deadline_ns'])
        attached();within(a['pressure_capture_deadline_ns'])
        counters=b.validate_pressure(baseline,pressure)
        if not isinstance(counters,dict) or set(counters)!={'rx_delta','tx_delta','link_reset_clean'}:
            raise ValueError('Complete validated pressure interval required')
        drops=counters['tx_delta']
        if not isinstance(drops,list) or len(drops)!=3 or any(type(x) is not int or x<0 for x in drops) or drops[0]<=0 or any(drops[1:]) or counters['link_reset_clean'] is not True:
            raise ValueError('Positive output0-only congestion required before recovery')
        result['pressure_counters']=counters
        within(a['recovery_probe_deadline_ns'])
        probes=b.probe_recovery(a['recovery_probe_deadline_ns'])
        attached();within(a['recovery_probe_deadline_ns'])
        after=b.capture('recovery',a['recovery_capture_deadline_ns'])
        attached();within(a['recovery_capture_deadline_ns'])
        # Includes source-mapped byte-exact delivery, no additional drops/errors,
        # no link reset and recovery traffic outside pressure accounting.
        if b.validate_recovery(pressure,after,probes) is not True:
            raise ValueError('Recovery-only raw interval not qualified')
        attached();within(a['private_ack_deadline_ns'])
        b.ack(ready['owned'],a['private_ack_deadline_ns'])
        within(a['private_ack_deadline_ns'])
        streams=b.results();check()
        result['accounting']=grade(p,generators=result['generators'],streams=streams,
                                   recovery=probes,**counters)
        result['status']='PASS_CONTENTION_PENDING_CLEANUP'
    except Exception as exc:
        result['error']=repr(exc)
    finally:
        clean=True
        if attempted:
            try:clean=b.cancel_owned() is True
            except BaseException as exc:clean=False;result['cleanup_error']=repr(exc)
        try:clean=(b.verify_cleanup() is True) and clean
        except BaseException as exc:clean=False;result['cleanup_check_error']=repr(exc)
        result['cleanup_known']=clean
        if not clean:result.update(status='FAIL_CONTENTION_CLEANUP_UNKNOWN',retain_leases=True)
        elif result['status']=='PASS_CONTENTION_PENDING_CLEANUP':
            result['status']='PASS_OFFLINE_CONTENTION_LIFECYCLE_NOT_HW_SIGNOFF'
        try:b.save(result)
        except BaseException as exc:raise CleanupUnknown('Contention result persistence failed; retain leases') from exc
    return result
