"""One bounded SRAM-only KD11 diagnostic trial; use the Optiplex lease wrapper."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import select
import signal
import socket
import subprocess
import termios
import time

NICS = {'enp21s0': '00:c0:88:01:f6:40', 'enp23s0': '00:c0:88:01:f6:42',
        'enp25s0': '00:c0:88:01:f6:44'}
LEASE = '/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
UART = '/dev/serial/by-path/pci-0000:00:14.0-usb-0:1:1.2-port0'
CONTROL_MAC = bytes.fromhex('024b44313101')


def decode_nic_reply(raw, tid, lane, host):
    from kd11_protocol import snapshot
    # AF_PACKET supplies Ethernet bytes without preamble/FCS. Do not synthesize FCS evidence.
    assert len(raw) == 312 and raw[:6] == host and raw[6:12] == CONTROL_MAC
    assert raw[12:20] == b'\x88\xb6KDRP\x01' + bytes([lane])
    assert int.from_bytes(raw[20:24], 'big') == tid and raw[24:28] == bytes(4)
    assert int.from_bytes(raw[28:32], 'big') > 0
    return snapshot(raw[32:])


def verify_files(root):
    manifest = json.loads((root / 'manifest.json').read_text())
    for name, digest in manifest['files'].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
    return manifest


def lifecycle(load, ready_golden, ready_candidate, traffic, record):
    """No candidate load until the actual recovery image has been measured ready."""
    candidate_attempted = False
    record['changed'] = True
    load('baseline', 'golden.bit')
    ready_golden('baseline')
    try:
        candidate_attempted = True
        load('candidate', 'candidate.bit')
        ready_candidate()
        record['traffic'] = traffic()
        record['trial_passed'] = True
    finally:
        if candidate_attempted:
            load('restore', 'golden.bit')
            ready_golden('restore')
            record['restored_kd09'] = True


def assess_startup_packets(packets, bad_packets=0):
    masks = []
    previous = None
    consecutive = 0
    stable_seen = False
    lost_after_stable = False
    gaps = 0
    for packet in packets:
        valid = len(packet) == 6 and packet[:3] == b'KD\x01'
        valid = valid and packet[5] == (packet[0] ^ packet[1] ^ packet[2] ^ packet[3] ^ packet[4])
        valid = valid and packet[4] <= 7
        if not valid:
            bad_packets += 1
            continue
        if previous is not None and (packet[3]-previous) % 256 != 1:
            gaps += 1
        previous = packet[3]
        mask = packet[4]
        masks.append(mask)
        if stable_seen and mask != 7:
            lost_after_stable = True
        consecutive = consecutive + 1 if mask == 7 else 0
        stable_seen |= consecutive >= 3
    good = consecutive >= 3 and not lost_after_stable and not gaps and not bad_packets
    return dict(status='PASS_STABLE3_LINKS_AFTER_BOUNDED_STARTUP' if good else 'NOT_READY',
                link_masks=masks, bad_packets=bad_packets, sequence_gaps=gaps,
                stable_seen=stable_seen, lost_after_stable=lost_after_stable)


def uart_ready(output, duration=15):
    fd = os.open(UART, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
    saved = termios.tcgetattr(fd)
    data = bytearray()
    raw = bytearray()
    packets = []
    bad = 0
    try:
        fcntl.ioctl(fd, termios.TIOCEXCL)
        cfg = termios.tcgetattr(fd)
        cfg[0] = cfg[1] = cfg[3] = 0
        cfg[2] = ((cfg[2] & ~(termios.PARENB | termios.CSTOPB | termios.CSIZE)) |
                  termios.CS8 | termios.CLOCAL | termios.CREAD)
        cfg[4] = cfg[5] = termios.B115200
        cfg[6][termios.VMIN] = cfg[6][termios.VTIME] = 0
        termios.tcsetattr(fd, termios.TCSANOW, cfg)
        end = time.monotonic() + duration
        while time.monotonic() < end:
            try:
                chunk = os.read(fd, 4096)
                data.extend(chunk)
                raw.extend(chunk)
            except BlockingIOError:
                pass
            while len(data) >= 6:
                if data[:3] != b'KD\x01':
                    del data[0]
                    continue
                packet = bytes(data[:6])
                if packet[5] != (packet[0] ^ packet[1] ^ packet[2] ^ packet[3] ^ packet[4]):
                    bad += 1
                    del data[0]
                    continue
                del data[:6]
                packets.append(packet)
            time.sleep(.02)
        result = assess_startup_packets(packets, bad)
        result.update(duration_s=duration, packets=[x.hex() for x in packets], raw_hex=raw.hex())
        output.write_text(json.dumps(result, indent=2)+'\n')
        assert result['status'] == 'PASS_STABLE3_LINKS_AFTER_BOUNDED_STARTUP', result['status']
        return result
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, saved)
        fcntl.ioctl(fd, termios.TIOCNXCL)
        os.close(fd)


def traffic_trial(output):
    from kd11_protocol import command, control_frame
    from virtual_traffic_vectors import frame
    host = bytes.fromhex(NICS['enp21s0'].replace(':', ''))
    sockets = []
    records = []
    with contextlib.ExitStack() as stack:
        for nic in NICS:
            s = stack.enter_context(socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)))
            s.bind((nic, 0))
            s.setblocking(False)
            sockets.append(s)
        tid = 0
        for lane in range(8):
            analyzer = (lane + 1) % 8
            run = 1700 + lane
            expected = [frame(lane, run, seq, 60, b'\xff' * 6)[8:-4] for seq in (1, 2, 3)]
            seen = [[] for _ in sockets]
            trace = []
            events = []

            def exchange(target, cmd):
                nonlocal tid
                tid += 1
                wire = control_frame(target, tid, cmd, host=host)
                sockets[0].send(wire[8:-4])
                deadline = time.monotonic() + 2
                reply = None
                while time.monotonic() < deadline:
                    readable, _, _ = select.select(sockets, [], [], min(.05, max(0, deadline-time.monotonic())))
                    for s in readable:
                        raw, address = s.recvfrom(4096)
                        events.append(dict(port=sockets.index(s), packet_type=address[2], raw=raw.hex()))
                        (output / f'lane-{lane}-events.json').write_text(json.dumps(events, indent=2)+'\n')
                        assert len(events) <= 256, 'Unexpected traffic volume in finite trial'
                        if address[2] == socket.PACKET_OUTGOING:
                            continue
                        port = sockets.index(s)
                        if raw[6:12] == CONTROL_MAC and raw[12:18] == b'\x88\xb6KDRP':
                            assert port == 0 and reply is None
                            reply = decode_nic_reply(raw, tid, target, host)
                            trace.append(raw.hex())
                        elif raw[12:18] == b'\x88\xb5KD11':
                            assert raw in expected, ('unexpected KD11 data', port, raw.hex())
                            seen[port].append(raw)
                    # Retain a fixed receive window after reply so finite data cannot be missed.
                assert reply is not None, ('missing reply', tid, target)
                return reply

            exchange(analyzer, command('arm', run=run, count=3, size=60,
                                      destination=(1 << 48)-1, sources=1 << lane))
            exchange(lane, command('start', run=run, count=3, period=10000, size=60,
                                  destination=(1 << 48)-1))
            final = exchange(analyzer, command('disarm'))
            record = dict(generator=lane, analyzer=analyzer, run=run, snapshot=final,
                          replies=trace, received=[[raw.hex() for raw in rows] for rows in seen])
            (output / f'lane-{lane}.json').write_text(json.dumps(record, indent=2)+'\n')
            assert seen == [expected] * 3, ('finite byte/conservation mismatch', lane)
            assert final['analyzer_complete'] and not final['analyzer_busy']
            assert final['run'] == run and final['counters']['good'] == 3
            assert final['counters']['bad'] == 0 and final['source_good'][lane] == 3
            records.append(record)
    return dict(status='PASS8_GENERATORS8_ANALYZERS_72_NIC_DATA_FRAMES_24_REPLIES',
                lanes=records, fcs_scope='NIC receive FCS filtering; no independent wire-FCS capture',
                scope='Finite 60-byte broadcast/control smoke, no throughput/soak/latency qualification')


def run_traffic(output, extended=False, concurrent=False, native=False):
    if native:
        from kd11_native_traffic import traffic_trial as native_trial
        return native_trial(output)
    if concurrent:
        from kd11_concurrent_traffic import traffic_trial as concurrent_trial
        return concurrent_trial(output)
    if extended:
        from kd11_extended_traffic import traffic_trial as extended_trial
        return extended_trial(output)
    return traffic_trial(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--guarded-local-leases', action='store_true')
    parser.add_argument('--inherited-lease-fd', type=int, choices=(0,))
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--extended', action='store_true')
    group.add_argument('--concurrent', action='store_true')
    group.add_argument('--native', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    verify_files(root)
    if not args.execute:
        print('Prepared; no hardware access. Requires Optiplex lease wrapper and root for AF_PACKET.')
        return
    assert args.guarded_local_leases and os.geteuid() == 0
    assert Path('/etc/hostname').read_text().strip() == 'CODEX-HIL-STATION1'
    if args.inherited_lease_fd is not None:
        assert os.readlink('/proc/self/fd/0') == LEASE
        lease_stream = os.fdopen(os.dup(0), 'r')
    else:
        lease_stream = Path(LEASE).open('r')
    with lease_stream as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        usb = Path('/sys/bus/usb/devices/1-1')
        assert (usb/'idVendor').read_text().strip() == '0403' and (usb/'idProduct').read_text().strip() == '6011'
        tty = (Path('/sys/class/tty')/Path(UART).resolve().name/'device').resolve()
        assert usb.resolve() in tty.parents
        for nic, mac in NICS.items():
            assert (Path('/sys/class/net')/nic/'address').read_text().strip() == mac
            assert not json.loads(subprocess.check_output(['ip','-j','-d','link','show',nic]))[0].get('xdp')
            features = subprocess.check_output(['ethtool', '-k', nic], text=True)
            assert 'rx-all: off' in features and 'rx-fcs: off' in features
        assert not Path('/proc/net/pktgen').exists()
        with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, 0):
            pass  # Privilege proof before the first FPGA write.
        output = root/'results'
        output.mkdir(exist_ok=False)
        record = dict(status='RUNNING', changed=False, trial_passed=False, restored_kd09=False)

        def interrupted(signum, frame):
            raise InterruptedError(f'signal {signum}')

        signal.signal(signal.SIGTERM, interrupted)
        signal.signal(signal.SIGINT, interrupted)

        def run(name, command, seconds):
            result = subprocess.run(command, cwd=root, capture_output=True, text=True,
                                    timeout=seconds, pass_fds=(lease.fileno(),))
            (output/(name+'.log')).write_text(result.stdout+result.stderr)
            assert result.returncode == 0, name
            return result

        def load(name, image):
            if args.native:
                from kd11_native_traffic import CHILD_CLEANUP_UNKNOWN
                assert not CHILD_CLEANUP_UNKNOWN, 'Native child cleanup unknown; retain leases before any load'
            verify_files(root)
            run(name, ['openocd','-f','ekf_panel_jtag.cfg','-c',f'init; pld load 0 {image}; shutdown'],180)

        def golden_ready(name):
            run(name+'-ready', ['python3','wait_panel_ready.py','--lock-fd',str(lease.fileno()),
                               '--version','9','--output',str(output/(name+'-ready.json'))],55)

        try:
            identity = run('identity', ['openocd','-f','ekf_panel_jtag.cfg','-c','init; scan_chain; shutdown'],25)
            assert '0x13636093' in (identity.stdout+identity.stderr).lower()
            lifecycle(load, golden_ready, lambda:uart_ready(output/'candidate-startup.json'),
                      lambda:run_traffic(output, args.extended, args.concurrent, args.native), record)
            record['status'] = 'PASS_FINITE_KD11_TRIAL_KD09_RESTORED'
        except BaseException as error:
            record.update(status='STOPPED_REQUIRES_REVIEW', error=repr(error))
            raise
        finally:
            if record['changed'] and not record['restored_kd09']:
                # Preserve the canonical remote lease on failed recovery; no retry or HW action.
                guard = os.fork()
                if guard == 0:
                    os.setsid()
                    sink = os.open('/dev/null', os.O_RDWR)
                    for number in (0, 1, 2):
                        os.dup2(sink, number)
                    if sink > 2:
                        os.close(sink)
                    signal.signal(signal.SIGTERM, signal.SIG_DFL)
                    signal.signal(signal.SIGINT, signal.SIG_DFL)
                    while True:
                        signal.pause()
                record['remote_recovery_lease_guard_pid'] = guard
            (output/'result.json').write_text(json.dumps(record,indent=2)+'\n')
            if record['changed'] and not record['restored_kd09']:
                raise SystemExit(3)


if __name__ == '__main__':
    main()
