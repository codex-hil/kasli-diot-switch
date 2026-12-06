#!/usr/bin/env python3
"""Summarize measured subsystem reports; never equate partial timing with signoff."""
import json,re
from pathlib import Path
r=Path(__file__).resolve().parents[1]
def resource(p):
 if not p.exists():return None
 s=p.read_text();out={}
 for key,name in [('lut','Slice LUTs'),('ff','Slice Registers'),('bram36','Block RAM Tile'),('dsp','DSPs'),('gtp','GTPE2_CHANNEL'),('bufg','BUFGCTRL'),('pll','PLLE2_ADV'),('mmcm','MMCME2_ADV')]:
  m=re.search(r'^\|\s*'+re.escape(name)+r'\*?\s*\|\s*([\d.]+)\s*\|',s,re.M)
  out[key]=float(m[1]) if m else None
 return out
def timing(p):
 if not p.exists():return None
 s=p.read_text();m=re.search(r'WNS\(ns\).*?\n\s*-+.*?\n\s*([-\d.]+)\s+([-\d.]+)\s+(\d+)\s+(\d+)\s+([-\d.]+)\s+([-\d.]+)',s,re.S)
 if not m:raise ValueError(p)
 out=dict(zip(['wns','tns','setup_failing','setup_total','whs','ths'],map(float,m.groups())))
 for name in ['no_clock','unconstrained_internal_endpoints']:
  q=re.search(r'checking '+name+r' \((\d+)\)',s);out[name]=int(q[1]) if q else None
 out['internal_timing_met']=out['wns']>=0 and out['whs']>=0 and out['no_clock']==0 and out['unconstrained_internal_endpoints']==0
 return out
rows=[]
for d in sorted((r/'evidence').glob('full-*')):
 syn=resource(d/'synth_utilization.rpt')
 if syn is None:continue
 manifest=json.loads((d/'source_manifest.json').read_text()) if (d/'source_manifest.json').exists() else None
 row={'configuration':d.name,'part':'xc7a200tffg1156-3','toolchain':'Vivado2025.2',
 'project_version':'prototype-v0.1-development','source_manifest':manifest,
 'synthesis':syn,'route':resource(d/'route_utilization.rpt'),
 'timing':timing(d/'route_timing.rpt'),
 'rechecked_timing':timing(d/'recovered_clock_timing.rpt'),
 'optimized_route':resource(d/'optimized_utilization.rpt'),
 'optimized_timing':timing(d/'optimized_timing.rpt'),
 'final_product_signoff':False}
 rows.append(row)
(r/'evidence/subsystem-summary.json').write_text(json.dumps(rows,indent=2)+'\n')
lines=['# Measured prototype subsystems','', 'Vivado2025.2,XC7A200TFFG1156-3; prototype-v0.1-development. Full product acceptance remains open.','',
 '| Configuration | Synth LUT/FF/BRAM36 | Route LUT/FF/BRAM36 | WNS/WHS ns | Unclocked/internal unconstrained |',
 '|---|---|---|---|---|']
for x in rows:
 def cells(v):return '—' if v is None else '/'.join('?' if v[k] is None else f'{v[k]:g}' for k in ['lut','ff','bram36'])
 t=x['optimized_timing'] or x['rechecked_timing'] or x['timing'];ts='—' if not t else f"{t['wns']:g}/{t['whs']:g}"
 uc='—' if not t else f"{t['no_clock']}/{t['unconstrained_internal_endpoints']}"
 lines.append(f"| {x['configuration']} | {cells(x['synthesis'])} | {cells(x['optimized_route'] or x['route'])} | {ts} | {uc} |")
(r/'evidence/subsystem-comparison.md').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
