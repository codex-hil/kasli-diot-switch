"""Pure staged 2-to-1 accounting. No hardware admission or device operations.

The old 100-frame native/generator contracts remain closed. This candidate needs
its own versioned native receiver, transaction, deadline and raw evidence replay.
"""
from kd09_sustained_contract import integer

PROFILE = 'kd09-contention-2x100k-1514b-80k-v1'
SOURCES = ('enp23s0', 'enp25s0')
BANKS = {'enp23s0': 2, 'enp25s0': 1}
FIELDS = {'expected', 'unique', 'missing', 'duplicates', 'reordered',
          'invalid_sequence', 'wrong_source', 'malformed_frames'}

def plan():
    return dict(profile=PROFILE, sources=list(SOURCES), destination='enp21s0',
                source_banks=dict(BANKS), destination_bank=0, count_per_source=100000,
                size_without_fcs=1514, requested_pps_per_source=80000,
                nominal_offered_ns=1250000000, minimum_overlap_ns=1125000000,
                maximum_command_ns=3250000000, maximum_background=16,
                recovery_frames_per_source=1, recovery_size_without_fcs=60)

def grade(p, *, generators, streams, rx_delta, tx_delta, link_reset_clean,
          recovery):
    if p != plan():
        raise ValueError('Exact closed contention plan required')
    if not isinstance(generators, dict) or set(generators) != set(SOURCES):
        raise ValueError('Exactly two generator records required')
    intervals = []
    for source in SOURCES:
        g = generators[source]
        if not isinstance(g, dict) or set(g) != {'count', 'size_without_fcs',
                'requested_pps', 'errors', 'started_ns', 'ended_ns', 'command_ns'}:
            raise ValueError('Complete normalized generator record required')
        for value in g.values(): integer(value)
        if (g['count'], g['size_without_fcs'], g['requested_pps'], g['errors']) != (100000, 1514, 80000, 0):
            raise ValueError('Wrong generator tuple or errors')
        elapsed = g['ended_ns'] - g['started_ns']
        if not 1187500000 <= elapsed <= 3250000000 or not elapsed <= g['command_ns'] <= 3250000000:
            raise ValueError('Actual generator duration/command budget failed')
        intervals.append((g['started_ns'], g['ended_ns']))
    overlap = min(x[1] for x in intervals) - max(x[0] for x in intervals)
    if overlap < p['minimum_overlap_ns']:
        raise ValueError('Insufficient observed overlap for sustained contention')
    if not isinstance(streams, dict) or set(streams) != set(SOURCES):
        raise ValueError('Two complete native sequence records required')
    unique = missing = 0
    for source in SOURCES:
        row = streams[source]
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError('Complete native sequence schema required')
        for value in row.values(): integer(value)
        if row['expected'] != 100000 or not 0 < row['unique'] <= 100000 or row['unique'] + row['missing'] != 100000:
            raise ValueError('Source starvation or count mismatch')
        if any(row[k] for k in FIELDS - {'expected', 'unique', 'missing'}):
            raise ValueError('Sequence integrity failed')
        unique += row['unique']; missing += row['missing']
    for values in (rx_delta, tx_delta):
        if not isinstance(values, list) or len(values) != 3:
            raise ValueError('Three-port counter deltas required')
        for value in values: integer(value)
    if any(rx_delta[BANKS[s]] < 100000 for s in SOURCES):
        raise ValueError('Offered frames absent from ingress')
    background = sum(rx_delta) - 200000
    if not 0 <= background <= 16 or any(tx_delta[1:]) or link_reset_clean is not True:
        raise ValueError('Background, other-output drops or link/reset failed')
    if not 0 < missing < 200000 or not missing <= tx_delta[0] <= missing + background:
        raise ValueError('No proved congestion or unexplained loss')
    if not isinstance(recovery, list) or len(recovery) != 2:
        raise ValueError('Exactly two post-pressure byte-exact probes required')
    for source, row in zip(SOURCES, recovery):
        if not isinstance(row, dict) or set(row) != {'source', 'sent_hex', 'received_hex'} or row['source'] != source:
            raise ValueError('Recovery source/schema mismatch')
        try: payload = bytes.fromhex(row['sent_hex'])
        except (TypeError, ValueError): raise ValueError('Invalid recovery frame') from None
        mac = '00c08801f642' if source == SOURCES[0] else '00c08801f644'
        if len(payload) != 60 or payload[6:12].hex() != mac or payload[:6].hex() != '00c08801f640' or row['received_hex'] != [row['sent_hex']]:
            raise ValueError('Recovery is not byte-exact for the mapped source')
    return dict(status='PASS_OFFLINE_CONTENTION_ACCOUNTING_NOT_HARDWARE_SIGNOFF',
                unique=unique, missing=missing, tx_overflow=tx_delta[0],
                unattributed_ingress=background, observed_overlap_ns=overlap,
                scope='Raw CRC/counter freshness, NIC loss, native owner/ACK/EOF, recovery timing and fixture restoration require independent replay')
