from panel_pktgen_calibrate import validate
validate('enp21s0','enp23s0',10000,1514,10000)
for args in [('enp0s31f6','enp23s0',10000,1514,10000),('enp21s0','enp21s0',10000,1514,10000),('enp21s0','enp23s0',0,1514,10000),('enp21s0','enp23s0',100001,1514,10000),('enp21s0','enp23s0',10000,9000,10000),('enp21s0','enp23s0',100000,1514,1000)]:
 try:validate(*args)
 except ValueError:pass
 else:raise AssertionError(args)
print('PASS pktgen limits reject management, same-port, indefinite/excessive count, jumbo and long runs')
from panel_pktgen_calibrate import pairs_for
assert pairs_for('duplex','enp21s0','enp23s0')==[('enp21s0','enp23s0'),('enp23s0','enp21s0')]
cycle=pairs_for('cycle','enp21s0','enp23s0')
assert len(cycle)==3 and {a for a,b in cycle}=={b for a,b in cycle}
print('PASS unique full-duplex and cyclic source/egress mappings')

from panel_pktgen_calibrate import select_cpus
assert select_cpus(None,{0,1,2,3},3)==[0,1,2]
assert select_cpus('0,2,0',{0,1,2,3},3)==[0,2,0]
for spec,allowed,count in [('0,1',{0,1},3),('0,,1',{0,1},3),('-1,0,1',{0,1},3),('0,1,9',{0,1},3),('x,0,1',{0,1},3),(None,{0,1},3)]:
 try:select_cpus(spec,allowed,count)
 except ValueError:pass
 else:raise AssertionError(spec)
print('PASS default/shared CPU assignments and invalid CPU rejection')
