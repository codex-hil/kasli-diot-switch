#!/usr/bin/env python3
"""Measure one fixed RTL revision across the requested port matrix; no hardware."""
import subprocess
from pathlib import Path
r=Path(__file__).resolve().parents[1]
configs=[(12,False),(12,True),(2,False),(4,False),(8,False),(11,False)]
for n,flood in configs:
 mode='flood' if flood else 'learning';label=f'{n}-verified-{mode}-real'
 args=[str(r/'.venv/bin/python'),str(r/'gateware/generate.py'),'--ports',str(n),'--shared-tx']
 suffix='-shared'
 if n>4:args+=['--common-diot-ref'];suffix='-diot-shared'
 if flood:args+=['--flood-only'];suffix+='-flood'
 with (r/'evidence'/f'generate-{label}.log').open('w') as f:subprocess.run(args,cwd=r,stdout=f,stderr=subprocess.STDOUT,check=True)
 with (r/'evidence'/f'full-{label}-console.log').open('w') as f:
  subprocess.run(['vivado','-mode','batch','-source','scripts/benchmark_full.tcl','-tclargs',label,f'{n}{suffix}','1','synth-only'],cwd=r,stdout=f,stderr=subprocess.STDOUT,check=True)
 print(f'SYNTH COMPLETE {label}',flush=True)
