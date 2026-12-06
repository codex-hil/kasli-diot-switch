#!/usr/bin/env python3
"""Isolated digital register-transaction tests; no hardware I2C access."""
from ghdl_cached import r,run
work=r/'evidence/startup-unit-work';work.mkdir(exist_ok=True)
flags=['--std=93c','--workdir='+str(work)]
for name in ['sfp_startup.vhd','sfp_startup_tb.vhd']:
 print(run(['-a',*flags,str(r/'prototypes/startup'/name)]),end='')
print(run(['-e',*flags,'sfp_startup_tb']),end='')
cases=[]
for a,b in [(False,False),(True,True),(False,True),(True,False)]:
 cases.append([f'-gPCA0={str(a).lower()}',f'-gPCA1={str(b).lower()}'])
for at in range(1,28):cases.append([f'-gFAULT_AT={at}'])
for code in [2,3,4,5]:cases.append(['-gFAULT_AT=2',f'-gFAULT_CODE={code}'])
cases += [['-gFAULT_AT=4','-gFAULT_CODE=6'],['-gBLOCK_REQUEST=true'],['-gRESET_MID=true'],['-gMCP_BANK1=true']]
for case in cases:
 s=run(['-r',*flags,'sfp_startup_tb',*case,'--assert-level=error','--stop-time=30us']);print(s,end='')
 assert 'All tests completed.' in s
 print('PASS startup', ' '.join(case))
print('PASS',len(cases),'offline startup cases; not physical I2C validation')
