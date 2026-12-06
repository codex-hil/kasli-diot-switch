"""Backend-driven orchestration; no live backend, CLI or device access here.

Backend must enforce inherited leases, qualified raw queue proofs, owned XDP
identity, bounded subprocesses/private ACK and actual monotonic timestamps.
These obligations are not established by the synthetic backend tests.
"""
from afxdp_fanin_barrier import FaninBarrier
from kd05_fanin_provider import snapshot

class CleanupUnknown(RuntimeError):
    """Caller must retain all device leases and report actual cleanup state."""

def execute(p,backend,source_banks):
    version=getattr(backend,'uart_version',5)
    if type(version) is not int or version not in (5,6,7,8,9):raise ValueError('Explicit supported UART version required')
    if version==9:
        from kd09_fanin_provider import snapshot,diagnostics_delta
    elif version==8:
        from kd08_fanin_provider import snapshot,diagnostics_delta
    elif version==7:
        from kd07_fanin_provider import snapshot,diagnostics_delta
    elif version==6:
        from kd06_fanin_provider import snapshot,diagnostics_delta
    else:
        from kd05_fanin_provider import snapshot
    gate=FaninBarrier(p);started=False;clean=False
    try:
        if backend.assert_lease() is not True:raise ValueError('Inherited device leases required')
        backend.assert_static()
        # Admission derives from decoded wire bytes, never backend booleans.
        snapshot(backend.capture_packet('preflight'))
        gate.preflight({'rx_lifetime64':True,'tx_overflow_lifetime64':True},backend.now())
        queues=backend.queue_proofs(p)
        # Before any receiver launch require both flows on one supported queue.
        sources={s for s,_ in p['pairs']}
        if not isinstance(queues,dict) or set(queues)!=sources or any(type(q) is not int or q not in (1,2) for q in queues.values()) or len(set(queues.values()))!=1:
            raise ValueError('Two qualified same-queue proofs required before launch')
        started=True # partial start failures also require owned-only cleanup
        ready=backend.start_receiver(p,queues)
        gate.ready(ready['owned'],ready['deadline'],queues,backend.now())
        before_raw=backend.capture_packet('baseline')
        gate.baseline(snapshot(before_raw),backend.attached(ready['owned']),backend.now())
        if hasattr(backend,'after_baseline'):backend.after_baseline(owned=ready['owned'],native_deadline_ns=ready['deadline'],baseline_raw=before_raw)
        gate.generation_start(backend.attached(ready['owned']),backend.now())
        generated=backend.generate(p)
        gate.generated(generated,backend.now())
        finished=backend.wait_finished()
        gate.finished(finished['owned'],backend.attached(ready['owned']),backend.now())
        after_raw=backend.capture_packet('final')
        gate.final(snapshot(after_raw),backend.attached(ready['owned']),backend.now())
        if version in (6,7,8,9):backend.save(f'kd{version:02d}-diagnostics-delta.json',diagnostics_delta(before_raw,after_raw))
        if hasattr(backend,'before_ack'):backend.before_ack(owned=ready['owned'],native_deadline_ns=ready['deadline'],pressure_before_raw=before_raw,pressure_after_raw=after_raw)
        token=gate.ack(ready['owned'],backend.attached(ready['owned']),backend.now())
        backend.write_private_ack(ready['owned'],token)
        streams=backend.receive_results()
        clean=backend.cleanup_owned() is True
        if not clean:raise CleanupUnknown('Owned RX cleanup unknown; retain device leases')
        backend.assert_static()
        if hasattr(backend,'finish_observer'):backend.finish_observer()
        if version in (7,8,9):
            diag=diagnostics_delta(before_raw,after_raw)
            if any(row['counter_deltas'][key] for row in diag['tx_progress'] for key in ('link_down_edges','reset_rise_edges','inactive_cycles')):raise ValueError('TX link/restart/inactivity inside trial; diagnostics retained')
        return gate.grade(streams,gate.rx_delta,source_banks,True,backend.now())
    except BaseException as error:
        if started and not clean:
            # No success ACK on failed acquisitions. Backend cancellation must
            # target only recorded owner; never detach an unrelated XDP program.
            try:cancelled=backend.cancel_owned() is True
            except BaseException as cleanup_error:
                raise CleanupUnknown('Cancellation failed; retain device leases') from cleanup_error
            if not cancelled:raise CleanupUnknown('Cancellation unknown; retain device leases') from error
        raise
    finally:
        if hasattr(backend,'cancel_observer') and backend.cancel_observer() is not True:
            raise CleanupUnknown('Observer process cleanup unknown; retain device leases')
