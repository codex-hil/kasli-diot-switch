"""Independent contention wholearchive replay; no exact runtime claim."""
import hashlib, json
from pathlib import Path
from kd09_fixture_policy_v2 import restored, baseline
from kd09_quiet_observer import quiet_interval
from afxdp_fanin_live import raw_window
ROOT = Path(__file__).resolve().parents[1]

def audit(p):
    p = Path(p)
    o = p / 'results'
    d = o / 'transaction'
    origin = json.loads((o / 'summary.json').read_text()).get('evidence_origin')
    if origin not in ('physical', 'synthetic'):
        raise ValueError('Evidence origin required')
    manifest = json.loads((p / 'result_hashes.json').read_text())
    actual = {str(f.relative_to(o)): hashlib.sha256(f.read_bytes()).hexdigest() for f in o.rglob('*') if f.is_file()}
    if actual != manifest:
        raise ValueError('Complete raw result manifest mismatch')
    for n, h in manifest.items():
        if not hashlib.sha256((o / n).read_bytes()).hexdigest() == h:
            raise ValueError(n)
    s = json.loads((o / 'summary.json').read_text())
    if not (not s['programmed'] and s['pktgen_absent'] and s['pcs_ready']):
        raise ValueError('Whole contention archive guard failed')
    state = json.loads((d / 'disconnected-result.json').read_text())
    j = json.loads((d / 'journal.json').read_text())
    if not state['exact_runtime_restored'] is False:
        raise ValueError('Whole contention archive guard failed')
    if not [x['index'] for x in j['rollback']] == list(reversed([x['index'] for x in j['attempts'] if x['status'] == 'APPLIED'])):
        raise ValueError('Whole contention archive guard failed')
    first = json.loads((d / 'baseline1.json').read_text())
    b = json.loads((d / 'baseline2.json').read_text())
    baseline(first)
    baseline(b)
    reports = []
    if not first['monotonic_ns'] < b['monotonic_ns'] or any((first[k] != b[k] for k in ('configured_profiles', 'profiles', 'management'))):
        raise ValueError('Two ordered unchanged configuration baselines required')
    previous = b['monotonic_ns']
    for label in ('restored1', 'restored2'):
        a = json.loads((d / (label + '.json')).read_text())
        if type(a['monotonic_ns']) is not int or a['monotonic_ns'] <= previous:
            raise ValueError('Stale restoration observation')
        previous = a['monotonic_ns']
        reports.append(restored(b, a))
    if not reports == state['restore_observations']:
        raise ValueError('Whole contention archive guard failed')
    r = dict(status='REPLAYED_FIXTURE_FAILURE', runtime_status=s['status'], transaction_status=state['status'], configuration_reports=reports, exact_runtime_restored=False)
    if s['status'] == 'PASS_KD09_CONTENTION_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED':
        if not (state['status'] == 'PASS_CONTENTION_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED' and (not state['retain_leases']) and (j['restoration_verified'] is True)):
            raise ValueError('Whole contention archive guard failed')
        if not (len(j['attempts']) == len(j['rollback']) == 12 and all((x['status'] == 'UNDONE' for x in j['rollback']))):
            raise ValueError('Whole contention archive guard failed')
        before = raw_window(json.loads((d / 'quiet-before-kd9.json').read_text()), 9)
        after = raw_window(json.loads((d / 'quiet-after-kd9.json').read_text()), 9)
        if not quiet_interval(before[0], before[-1]) == json.loads((d / 'quiet-admission.json').read_text()):
            raise ValueError('Whole contention archive guard failed')
        if not quiet_interval(before[-1], after[-1]) == json.loads((d / 'quiet-full-interval.json').read_text()):
            raise ValueError('Whole contention archive guard failed')
        cap = json.loads((d / 'quiesced-passive.json').read_text())
        if not (cap['rows'] == [] and (not cap['capped']) and (cap['ended_ns'] - cap['started_ns'] >= 20000000000) and all((x == dict(packets=0, drops=0) for x in cap['socket_statistics'].values()))):
            raise ValueError('Whole contention archive guard failed')
        from replay_kd09_contention_long_trial import replay
        from replay_kd09_contention_proofs import replay as replay_proofs
        stage = d / 'contention-stage'
        from kd09_contention_long_contract import PROFILE
        from kd09_contention_long_backend import NATIVE_SHA
        hashes=[line.split() for line in (stage/'hashes.txt').read_text().splitlines()]
        if [h for h,n in hashes if n=='afxdp_rx_contention_long']!=[NATIVE_SHA]:raise ValueError('Long candidate native hash pin missing')
        if state['test_result'].get('profile')!=PROFILE or state['test_result'].get('generator_parser_version')!=2:raise ValueError('Long stage profile/version receipt missing')
        trial = replay(stage / 'trial')
        proofs = replay_proofs(stage)
        if not state['test_result']['accounting'] == trial['accounting']:
            raise ValueError('Whole contention archive guard failed')
        if not state['test_result']['calibration_frames'] == state['test_result']['proof_frames'] == 2000:
            raise ValueError('Whole contention archive guard failed')
        if not all((row['status'] == 'PASS_CONFIGURATION_V2_PRECONFIGURED_PROFILE_BYTES' for row in reports)):
            raise ValueError('Whole contention archive guard failed')
        r.update(trial=trial, source_proofs=proofs)
        r['status'] = 'PASS_REPLAYED_LONG_CONTENTION1600000_V2_CONFIGURATION_RESTORED' if origin == 'physical' else 'PASS_SYNTHETIC_CONTENTION_ARCHIVE_REPLAY'
        r['evidence_origin'] = origin
    if set(s['final_xdp']) != {'enp21s0', 'enp23s0', 'enp25s0'}:
        raise ValueError('Three final NIC inspections required')
    for row in s['final_xdp'].values():
        if not all((row[k] == 0 for k in ('prog_id', 'drv_prog_id', 'skb_prog_id', 'hw_prog_id'))):
            raise ValueError('Whole contention archive guard failed')
    if not not (o / 'remaining-processes.txt').read_text().strip():
        raise ValueError('Whole contention archive guard failed')
    post = json.loads((o / 'postcheck.json').read_text())
    if set(post) != {'enp21s0', 'enp23s0', 'enp25s0'}:
        raise ValueError('Three final NIC state reports required')
    for row in post.values():
        if not (row[0]['operstate'] == 'UP' and row[0]['promiscuity'] == 0 and (not row[0].get('xdp'))):
            raise ValueError('Whole contention archive guard failed')
    if r['status'].startswith('PASS_'):
        if not (p / 'lease-release.json').exists():
            raise ValueError('Whole contention archive guard failed')
    if (p / 'lease-release.json').exists():
        release = json.loads((p / 'lease-release.json').read_text())
        if not (release['remote_session_closed'] and release['local_reacquire']):
            raise ValueError('Whole contention archive guard failed')
        r['leases_released'] = True
    return r
