#!/usr/bin/env python3
"""Validate composed RTL reply/data capture with independent host CRC models."""
import argparse
import hashlib
import json
from pathlib import Path
from kd11_protocol import decode_reply
from virtual_traffic_vectors import frame

def collect(root):
    log = (root/'dell-run.txt').read_text()
    if (root/'exit.txt').read_text().strip() != '0' or 'PASS full egress capture:' not in log or 'assertion failure' in log or 'Traceback' in log:
        raise ValueError('simulation did not pass')
    rows = [bytes.fromhex(row) for row in (root/'egress.txt').read_text().splitlines()]
    if len(rows) != 4:
        raise ValueError('expected exactly four frames')
    replies = []
    data_count = 0
    for raw in rows:
        if len(raw) == 324:
            reply = decode_reply(raw, expected_transaction=len(replies)+1, expected_lane=4)
            if reply['status'] != 0 or reply['generation'] != len(replies)+1 or any(raw[40:-4]):
                raise ValueError('unexpected reply payload')
            replies.append(reply)
        else:
            data_count += 1
            if raw != frame(0,100,data_count,60,bytes.fromhex('ffffffffffff')):
                raise ValueError('data frame bytes/order differ')
    if len(replies) != 2 or data_count != 2:
        raise ValueError('frame conservation')
    return dict(status='PASS_SIMULATION_AND_INDEPENDENT_BYTES_CRC_NOT_HARDWARE',
                reply_frames=2,data_frames=2,hardware_access=False,
                capture_sha256=hashlib.sha256((root/'egress.txt').read_bytes()).hexdigest())

if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args()
    print(json.dumps(collect(a.directory),indent=2))
