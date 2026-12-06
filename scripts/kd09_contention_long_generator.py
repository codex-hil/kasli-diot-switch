"""V2 explicit Current/Result error-field validation/raw kernel normalization; no process/device I/O."""
import re
from kd09_contention_long_contract import PROFILE, SOURCES, plan
from kd09_sustained_contract import integer

def validate(src, dst, count, size, pps, mode):
    if (src, dst, mode) != ('enp23s0', 'enp21s0', 'fanin') or any((type(v) is not int for v in (count, size, pps))) or (count, size, pps) != (800000, 1514, 80000):
        raise ValueError('Exact separate KD09 contention tuple required')

def normalize(record, started_ns, ended_ns):
    integer(started_ns)
    integer(ended_ns)
    command = ended_ns - started_ns
    p = plan()
    if not 0 < command <= p['maximum_command_ns']:
        raise ValueError('Whole generator command exceeds candidate budget')
    if not isinstance(record, dict) or record.get('status') != 'CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF' or record.get('cleanup') != 'owned pktgen module unloaded' or ('cleanup_error' in record):
        raise ValueError('Generator status/cleanup unqualified')
    if record.get('profile') != PROFILE or record.get('mode') != 'fanin' or record.get('pairs') != [[s, p['destination']] for s in SOURCES]:
        raise ValueError('Generator profile/topology mismatch')
    for key, value in [('count', 800000), ('size_without_fcs', 1514), ('requested_pps', 80000)]:
        if type(record.get(key)) is not int or record[key] != value:
            raise ValueError('Generator tuple mismatch')
    assignments = record.get('generator_cpu_assignment')
    if not isinstance(assignments, list) or len(assignments) != 2 or any((not isinstance(x, dict) for x in assignments)) or ({x.get('source') for x in assignments} != set(SOURCES)):
        raise ValueError('Exactly two source CPU assignments required')
    for x in assignments:
        integer(x.get('cpu'))
    if len({x['cpu'] for x in assignments}) != 2:
        raise ValueError('Distinct source CPUs required')
    texts = record.get('generator_results')
    expected = {'/proc/net/pktgen/' + s + '@kasli': s for s in SOURCES}
    if not isinstance(texts, dict) or set(texts) != set(expected):
        raise ValueError('Exact owned generator paths required')
    rows = {}
    for path, source in expected.items():
        text = texts[path]
        if not isinstance(text, str):
            raise ValueError('Raw kernel text required')
        result = re.findall('^Result: OK: (\\d+)\\(c(\\d+)\\+d(\\d+)\\) usec, (\\d+) \\((\\d+)byte,0frags\\)$', text, re.M)
        stamp = re.findall('started:\\s*(\\d+)us\\s+stopped:\\s*(\\d+)us', text)
        errors = re.findall('errors\\s*:\\s*(\\d+)', text)
        current = list(re.finditer('^\\s*pkts-sofar:\\s*(\\d+)\\s+errors:\\s*(\\d+)\\s*$', text, re.M))
        final = list(re.finditer('^\\s*(\\d+)pps\\s+(\\d+)Mb/sec\\s+\\((\\d+)bps\\)\\s+errors:\\s*(\\d+)\\s*$', text, re.M))
        if len(result) != 1 or len(stamp) != 1 or len(current) != 1 or (len(final) != 1) or (len(errors) != 2):
            raise ValueError('Exact Current and Result error totals required')
        c, f = (current[0], final[0])
        headers = list(re.finditer('^Current:\\s*$', text, re.M))
        if len(headers) != 1 or headers[0].start() >= c.start():
            raise ValueError('Current section header missing or misplaced')
        result_at = text.index('Result: OK:')
        if not c.start() < result_at < f.start() or int(c[1]) != 800000 or errors != ['0', '0'] or int(c[2]) or int(f[4]):
            raise ValueError('Current/Result count, errors or order failed')
        total, busy, idle, count, size = map(int, result[0])
        start, stop = map(int, stamp[0])
        if count != 800000 or size != 1514 or abs(total - busy - idle) > 2 or (abs(stop - start - total) > 2) or (not 9500000000 <= total * 1000 <= command):
            raise ValueError('Kernel count/runtime/interval mismatch')
        rows[source] = dict(count=count, size_without_fcs=size, requested_pps=80000, errors=0, started_ns=start * 1000, ended_ns=stop * 1000, command_ns=command)
    overlap = min((x['ended_ns'] for x in rows.values())) - max((x['started_ns'] for x in rows.values()))
    if overlap < p['minimum_overlap_ns']:
        raise ValueError('Kernel streams insufficiently overlap')
    return rows
