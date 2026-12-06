#!/usr/bin/env python3
"""KD11 internal command/snapshot codec. Offline only; no transport or hardware IO."""
import binascii
import argparse
import json

COUNTERS = ('total', 'good', 'bad', 'foreign', 'crc', 'length', 'content',
            'duplicates', 'reordered', 'gaps', 'protocol', 'stalls', 'arm_rejected')

def number(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(label)
    return value

def command(op, *, run=0, count=0, period=0, bad_crc=0, size=0, destination=0, sources=0):
    """Return 32 bytes, least significant byte first (not an Ethernet wire format)."""
    code = {'start': 1, 'stop': 2, 'arm': 3, 'disarm': 4}[op]
    values = (run, count, period, bad_crc, size, destination, sources)
    widths = (32, 32, 32, 32, 16, 48, 11)
    for value, width in zip(values, widths):
        number(value, 0, (1 << width) - 1, 'field range')
    if code in (2, 4):
        if any(values):
            raise ValueError('stop/disarm require zero configuration')
    else:
        number(run, 1, 0xffffffff, 'run')
        number(count, 1, 1000000, 'count')
        if size not in (60, 512, 1514) or destination == 0:
            raise ValueError('size/destination')
        if code == 1 and (period < size + 24 or count * period > 2000000000 or bad_crc > count):
            raise ValueError('start period/budget/bad CRC sequence')
        if code == 3 and sources == 0:
            raise ValueError('arm requires source mask')
    packed = code
    shift = 8
    for value, width in zip(values, widths):
        packed |= value << shift
        shift += width
    return packed.to_bytes(32, 'little')

def snapshot(raw):
    """Decode one coherent 2240-bit lane snapshot; generation travels separately."""
    if len(raw) != 280:
        raise ValueError('snapshot must contain exactly 280 bytes')
    bits = int.from_bytes(raw, 'little')
    if bits >> 2180:
        raise ValueError('nonzero reserved snapshot bits')
    def field(offset, width):
        return (bits >> offset) & ((1 << width) - 1)
    return dict(sent=field(0, 64), generator_rejected=field(64, 64),
                counters={name: field(128 + 64*i, 64) for i, name in enumerate(COUNTERS)},
                source_good=[field(960 + 64*i, 64) for i in range(11)],
                source_last=[field(1664 + 32*i, 32) for i in range(11)],
                run=field(2016, 32), commands_accepted=field(2048, 64),
                commands_rejected=field(2112, 64), generator_busy=bool(field(2176, 1)),
                analyzer_armed=bool(field(2177, 1)), analyzer_busy=bool(field(2178, 1)),
                analyzer_complete=bool(field(2179, 1)))

CONTROL_MAC = bytes.fromhex('024b44313101')

def control_frame(lane, transaction, cmd, host=bytes.fromhex('020000000099')):
    """Build a full raw control frame including preamble/FCS; does not transmit."""
    number(lane, 0, 7, 'lane')
    number(transaction, 1, 0xffffffff, 'transaction')
    if len(cmd) != 32 or len(host) != 6 or host[0] & 1 or host == bytes(6):
        raise ValueError('command/host')
    payload = CONTROL_MAC + host + bytes.fromhex('88b6') + b'KDCT' + bytes((1, lane)) + transaction.to_bytes(4, 'big') + bytes(cmd) + bytes(4)
    return b'\x55'*7 + b'\xd5' + payload + binascii.crc32(payload).to_bytes(4, 'little')

def decode_reply(raw, *, expected_transaction=None, expected_lane=None):
    """Validate a full raw reply and decode its snapshot; status is not success."""
    if len(raw) != 324 or raw[:8] != b'\x55'*7 + b'\xd5':
        raise ValueError('reply length/preamble')
    payload = raw[8:-4]
    if binascii.crc32(payload).to_bytes(4, 'little') != raw[-4:]:
        raise ValueError('reply FCS')
    if payload[:6] == bytes(6) or payload[0] & 1 or payload[6:12] != CONTROL_MAC or payload[12:14] != bytes.fromhex('88b6') or payload[14:18] != b'KDRP' or payload[18] != 1 or payload[19] >= 8 or payload[25:28] != bytes(3):
        raise ValueError('reply header')
    tid = int.from_bytes(payload[20:24], 'big')
    if tid == 0:
        raise ValueError('reply transaction')
    if expected_transaction is not None and tid != number(expected_transaction, 1, 0xffffffff, 'expected transaction'):
        raise ValueError('unexpected transaction')
    if expected_lane is not None and payload[19] != number(expected_lane, 0, 7, 'expected lane'):
        raise ValueError('unexpected lane')
    return dict(host=payload[:6].hex(':'), lane=payload[19], transaction=tid,
                status=payload[24], generation=int.from_bytes(payload[28:32], 'big'),
                snapshot=snapshot(payload[32:]))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('command', 'snapshot'))
    parser.add_argument('value', help='command JSON object or snapshot hex bytes')
    args = parser.parse_args()
    if args.action == 'command':
        print(command(**json.loads(args.value)).hex())
    else:
        print(json.dumps(snapshot(bytes.fromhex(args.value)), indent=2))
