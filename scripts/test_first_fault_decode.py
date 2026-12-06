from decode_first_fault import decode_first_fault
word=(1<<63)|(1<<51)|(1<<49)|(67<<16)|66
value=decode_first_fault(word);assert value['free_words']==66 and value['pending_words']==67 and value['headroom_failed'] and not value['size_failed']
size=(1<<63)|(1<<51)|(1<<48)|(17<<16)|256
assert decode_first_fault(size)['size_failed'] and decode_first_fault(0) is None
for bad in (-1,2**64,True,word|(1<<53),word|(1<<56),word^(1<<63),word^(1<<49),1<<63):
 try:decode_first_fault(bad)
 except ValueError:pass
 else:raise AssertionError(bad)
assert decode_first_fault((1<<63)|(1<<54)|(1<<48)|(65535<<16)|65535)['saturated']
print('PASS fault-word semantics, size/headroom, saturation and eight invalid words')
