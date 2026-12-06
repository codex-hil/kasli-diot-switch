"""Independent replay of archived first-stage result; accepts failure as failure."""
import json,hashlib,sys
from pathlib import Path
from afxdp_fanin_live import raw_window
from kd09_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import validated_rx_delta,snapshot_check
from kd09_single_transcript import Transcript
from kd09_sustained_contract import plan,grade
from kd09_generator_evidence import normalize
from afxdp_trial_checks import nic_delta
root=Path(__file__).resolve().parents[1];p=root/(sys.argv[1] if len(sys.argv)>1 else 'evidence/kd09-single-hardware-v1-2026-10-26');o=p/'results';c=o/'single'
for n,h in json.loads((p/'result_hashes.json').read_text()).items():assert hashlib.sha256((o/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text());assert not s['programmed'] and s['pktgen_absent'] and s['pcs_ready']
assert all(all(row[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for row in s['final_xdp'].values())
release=json.loads((p/'lease-release.json').read_text());assert release['local_reacquire'] and release['remote_session_closed'] and not (o/'remaining-processes.txt').read_text().strip()
r=dict(status='FAIL_REPLAYED_SINGLE_STAGE',runtime_status=s['status'],scope='One1s20k requested stage only, no5s/fullswitch/wire-rate qualification',leases_released=True)
try:
 before=raw_window(json.loads(sorted(c.glob('baseline-attempt-*-kd9.json'))[-1].read_text()),9)[-1]
 after=raw_window(json.loads((c/'final-attempt-0-kd9.json').read_text()),9)[-1]
 d=diagnostics_delta(before,after);rx=validated_rx_delta(snapshot(before),snapshot(after));tx=snapshot_check(snapshot(before),snapshot(after))
 r.update(rx_delta=rx,tx_delta=tx,diagnostics=d,aggregate_background=sum(rx)-20000)
 r['native_records']=[json.loads(line) for line in (c/'receiver-stdout.txt').read_text().splitlines() if line.startswith('{')]
 r['generator']=json.loads((c/'generator-normalized.json').read_text())
 g=r['generator'];assert normalize(plan('kd09-single-1s-20k'),json.loads((c/'generator.json').read_text()),command_started_ns=g['command_started_ns'],command_ended_ns=g['command_ended_ns'])==g
 saved=json.loads((c/'single-result.json').read_text());t=Transcript(plan('kd09-single-1s-20k'),5)
 lines=(c/'receiver-stdout.txt').read_text().splitlines()
 for line in lines[:4]:t.feed(line)
 t.ack(observed_owner=saved['admission']['owned'],now_ns=saved['ack_ns'])
 for line in lines[4:]:t.feed(line)
 stderr=json.loads((c/'receiver-stderr.json').read_text());receiver=t.finish(stderr['returncode'])
 g=json.loads((c/'generator-normalized.json').read_text());norm=normalize(t.p,json.loads((c/'generator.json').read_text()),command_started_ns=g['command_started_ns'],command_ended_ns=g['command_ended_ns']);assert norm==g
 bn=json.loads((c/'baseline-nic-attached.json').read_text());an=json.loads((c/'final-nic-attached.json').read_text());assert bn['owned']==an['owned']==t.owned and bn['monotonic_ns']<t.deadline<=an['monotonic_ns'];assert nic_delta(bn['stats'],an['stats'])==json.loads((c/'nic-delta.json').read_text())
 link=not any(row['counter_deltas'][k] for row in d['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles'))
 result=grade(t.p,generator=g,receiver=receiver,rx_delta=rx,tx_delta=tx,source_bank=2,link_reset_clean=link)
 assert saved['result']==result and saved['diagnostics']==d and s['status']=='PASS_KD09_SINGLE_1S_20K'
 r.update(status='PASS_REPLAYED_SINGLE_1S_20K',grade=result,rx_delta=rx,tx_delta=tx,diagnostics=d)
except (ValueError,AssertionError,FileNotFoundError,IndexError,KeyError) as e:
 assert not s['status'].startswith('PASS_'),'Runtime success inconsistent with replay'
 r['reason']=repr(e);r['runtime_error']=s.get('error')
ready=json.loads((o/'final-ready.json').read_text());cap=json.loads((o/Path(ready['windows'][-1]['capture']).name).read_text());from decode_panel_rx_spacing import decode
last=decode(raw_window(cap,9)[-1]);r['post_cleanup_state']={k:last[k] for k in ('tx_overflow','tx_first_fault_raw','trace')}
(p/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
