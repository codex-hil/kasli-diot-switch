"""Decode a first-unsafe-decision word, not a monotonic event counter."""
def decode_first_fault(word):
 if type(word) is not int or not 0<=word<2**64:raise ValueError('Invalid64-bit fault word')
 if word==0:return None
 if not word>>63:raise ValueError('Nonzero unpublished fault')
 if word&((1<<53)|(127<<56)):raise ValueError('Reserved first-fault bits')
 fields=dict(free_words=word&65535,pending_words=(word>>16)&65535,allocating_words=(word>>32)&65535,size_failed=bool(word&(1<<48)),headroom_failed=bool(word&(1<<49)),earlier_sticky=bool(word&(1<<50)),metadata_ready=bool(word&(1<<51)),precommit=bool(word&(1<<52)),saturated=bool(word&(1<<54)),first_at_commit=bool(word&(1<<55)))
 if fields['precommit']:raise ValueError('Unsupported precommit fault publication')
 if not any(fields[n] for n in ('size_failed','headroom_failed','earlier_sticky')):raise ValueError('No unsafe data predicate')
 if not fields['saturated'] and fields['headroom_failed']!=(fields['pending_words']+fields['allocating_words']>fields['free_words']):raise ValueError('Inconsistent recorded headroom')
 return fields
