"""Stage/execute one frozen KD11 trial while holding the canonical Optiplex leases."""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

LOCKS = sorted(['ekf-CODEX-HIL-STATION1.lock', 'kasli-diot-00001.lock',
                'kasli-diot-EKF-STATION1-usb1-1.lock'] +
               [f'ekf-nic-{mac}.lock' for mac in ['00c08801f640', '00c08801f642', '00c08801f644']])
REMOTE = '/home/codex-hil/workspaces/kd11-trial-20261125-v1'
HOST = 'codex-hil@192.168.2.13'
SSH_OPTIONS = ['-i', '/home/codex-hil/.ssh/pqc_debug_station1', '-o', 'IdentitiesOnly=yes',
               '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
               '-o', 'HostKeyAlias=192.168.2.12', '-o', 'ConnectTimeout=10']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--sudo-password-file', type=Path)
    args = parser.parse_args()
    bundle = args.bundle.resolve()
    manifest = json.loads((bundle/'manifest.json').read_text())
    for name, digest in manifest['files'].items():
        assert hashlib.sha256((bundle/name).read_bytes()).hexdigest() == digest, name
    expected = hashlib.sha256((bundle/'manifest.json').read_bytes()).hexdigest()
    ssh = ['ssh', *SSH_OPTIONS, HOST]
    record = dict(status='STAGING', programmed=False, local_leases=LOCKS)
    result_path = bundle.parent/'execution.json'
    with contextlib.ExitStack() as stack:
        for name in LOCKS:
            lease = stack.enter_context((Path('/home/codex-hil/.cache')/name).open('a+'))
            try:
                fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                record.update(status='SHARED_HARDWARE_BUSY', busy_lock=name,
                              all_acquired_leases_released_on_return=True)
                result_path.write_text(json.dumps(record, indent=2)+'\n')
                print(json.dumps(record, indent=2))
                return
        assert subprocess.check_output([*ssh, 'hostname'], text=True, timeout=20).strip() == 'CODEX-HIL-STATION1'
        probe = subprocess.run([*ssh, f'test -d {REMOTE}'], timeout=20)
        if probe.returncode:
            subprocess.run([*ssh, f'mkdir -p /home/codex-hil/workspaces && mkdir {REMOTE}'], check=True, timeout=20)
            subprocess.run(['rsync', '-a', '-e', 'ssh '+' '.join(SSH_OPTIONS),
                            str(bundle)+'/', HOST+':'+REMOTE+'/'], check=True, timeout=120)
        digest = subprocess.check_output([*ssh, f'sha256sum {REMOTE}/manifest.json'], text=True, timeout=20)
        assert digest.split()[0] == expected
        assert subprocess.run([*ssh, f'test ! -e {REMOTE}/results'], timeout=20).returncode == 0, 'One-attempt directory already used'
        record.update(status='STAGED_NOT_EXECUTED', remote=REMOTE, manifest_sha256=expected)
        if args.execute:
            password = None
            sudo = 'sudo -n'
            if args.sudo_password_file:
                password = args.sudo_password_file.read_bytes().rstrip(b'\r\n') + b'\n'
                assert password.strip() and b'\n' not in password[:-1]
                sudo = "sudo -S -p ''"
            command = (f'{sudo} timeout --signal=TERM --kill-after=240 850 '
                       f'/usr/bin/python3 {REMOTE}/kd11_physical_runner.py '
                       '--execute --guarded-local-leases')
            # Password stays on stdin, never in command arguments, bundles or logs.
            result = subprocess.run([*ssh, command], input=password, capture_output=True, timeout=1120)
            (bundle.parent/'remote.stdout').write_bytes(result.stdout)
            (bundle.parent/'remote.stderr').write_bytes(result.stderr)
            subprocess.run(['rsync', '-a', '-e', 'ssh '+' '.join(SSH_OPTIONS),
                            HOST+':'+REMOTE+'/results/', str(bundle.parent/'results')+'/'], timeout=120)
            record.update(status='REMOTE_ATTEMPT_FINISHED_REVIEW_RESULTS', exit_code=result.returncode,
                          programmed='See measured results; root preflight can refuse before any write')
            if result.returncode == 3:
                guard = os.fork()
                if guard == 0:
                    os.setsid()
                    sink = os.open('/dev/null', os.O_RDWR)
                    for number in (0, 1, 2):
                        os.dup2(sink, number)
                    if sink > 2:
                        os.close(sink)
                    while True:
                        signal.pause()
                record.update(status='MANUAL_RECOVERY_REQUIRED_LOCAL_AND_REMOTE_LEASES_RETAINED',
                              local_recovery_lease_guard_pid=guard)
        result_path.write_text(json.dumps(record, indent=2)+'\n')
        print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
