"""Pinned failed-attempt forensic replay; no HW or implied causal attribution."""
import hashlib,json
from pathlib import Path
from decode_panel_rx_spacing import StreamDecoder
ROOT=Path(__file__).resolve().parents[1]
def analyze():
 p=ROOT/'evidence/kd09-cycle-hardware-v1-2026-10-27';o=p/'results';manifest=json.loads((p/'result_hashes.json').read_text())
 for n,h in manifest.items():
  if hashlib.sha256((o/n).read_bytes()).hexdigest()!=h:raise ValueError('Changed failed-attempt evidence')
 d=o/'transaction';trial=d/'cycle-stage/trial';c=json.loads((d/'cycle-baseline-1-kd9.json').read_text());decoder=StreamDecoder();rows=decoder.feed(bytes.fromhex(c['raw_hex']))
 if decoder.bad_packets or rows!=c['packets'] or [r['link_mask'] for r in rows]!=[7,0,0]:raise ValueError('Unexpected raw transition')
 first,last=rows[0],rows[-1];ports=[]
 for a,b in zip(first['tx_progress'],last['tx_progress']):
  x,y=a['counters'],b['counters'];delta={k:y[k]-x[k] for k in ('link_down_edges','reset_rise_edges','inactive_cycles','accepted_byte_cycles')}
  if any(v<0 for v in delta.values()):raise ValueError('Counter reset not comparable')
  ports.append(dict(port=a['port'],delta=delta))
 cmds=[json.loads(f.read_text()) for f in d.glob('command-*.json')]
 capture=next(x for x in cmds if str(d/'cycle-baseline-1-kd9.json').split('/transaction/')[-1] in ' '.join(x['argv']) and 'capture_panel_counters.py' in ' '.join(x['argv']))
 lines=json.loads((trial/'receiver-lines.json').read_text());ends={n:int(next(s.split()[1] for s in text if s.startswith('RX_DEADLINE_NS '))) for n,text in lines.items()}
 if (trial/'generator.json').exists():raise ValueError('Unexpected cycle generator')
 return dict(status='RAW_REPLAYED_STARTUP_ALL_LINK_DOWN_NO_CYCLE_GENERATOR',link_masks=[r['link_mask'] for r in rows],ports=ports,receive_deadline_skew_ns=max(ends.values())-min(ends.values()),capture_start_after_latest_native_start_ns=capture['started_ns']-(max(ends.values())-35000000000),capture_command_ns=capture['ended_ns']-capture['started_ns'],cause='UNKNOWN; temporal association with three AF_XDP starts does not establish causal mechanism',scope='Failed attempt preserved; no physical retry, no masked counter transitions or relaxed traffic guards')
if __name__=='__main__':print(json.dumps(analyze(),indent=2))
