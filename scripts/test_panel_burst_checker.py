from panel_burst_test import compare_burst
expected={0:[b'a',b'b'],1:[b'c'],2:[]}
assert not compare_burst(expected,expected)
for bad in [{0:[b'b',b'a'],1:[b'c'],2:[]},{0:[b'a'],1:[b'c'],2:[]},{0:[b'a',b'b',b'b'],1:[b'c'],2:[]},{0:[b'a',b'b'],1:[],2:[b'c']}]:assert compare_burst(expected,bad)
print('PASS burst checker rejects reordering, loss, duplicates and wrong egress')
