"""Strict offline 448-bit trace reply/bulk decoder. No device access."""
def decode(words):
 if not isinstance(words,(list,tuple)) or len(words)!=14 or any(type(w) is not int or not 0<=w<2**32 for w in words):raise ValueError('Fourteen32bit words required')
 bits=sum(w<<(32*i) for i,w in enumerate(words))
 def field(start,width):return (bits>>start)&((1<<width)-1)
 index=field(320,6);count=field(262,7);cursor=field(269,6);wrapped=field(275,1)
 if field(424,24) or field(326,2) or field(278,10) or field(192,64):raise ValueError('Reply error or reserved bits')
 if not field(277,1) or field(276,1) or not field(360,64) or not field(328,32) or not field(288,32):raise ValueError('Invalid reply/session/generation')
 if field(256,6)!=index or not 1<=count<=64 or (wrapped and count!=64) or (not wrapped and (index>=count or cursor!=count%64)):raise ValueError('Incoherent row identity/header')
 event=field(160,16);flags=field(176,16)
 if not event or event&~63 or flags&~1023 or (event&4 and event&8):raise ValueError('Invalid event/flag mask')
 return dict(index=index,count=count,cursor=cursor,wrapped=bool(wrapped),session=field(360,64),transaction=field(328,32),generation=field(288,32),cycle=field(0,64),free=field(64,16),pending=field(80,16),allocating=field(96,16),address=field(112,16),ordinal=field(128,32),event=event,flags=flags)
def bulk(replies):
 if not isinstance(replies,(list,tuple)) or not replies:raise ValueError('Complete nonempty row collection required')
 rows=[decode(words) for words in replies];first=rows[0];count=first['count']
 if len(rows)!=count or {r['index'] for r in rows}!=set(range(count)):raise ValueError('Partial/duplicate row collection')
 if any(any(r[k]!=first[k] for k in ('count','cursor','wrapped','session')) for r in rows):raise ValueError('Mixed capture/session metadata')
 if len({r['transaction'] for r in rows})!=count or len({r['generation'] for r in rows})!=count:raise ValueError('Repeated row transaction/generation')
 byindex={r['index']:r for r in rows};order=[(first['cursor']+i)%64 for i in range(64)] if first['wrapped'] else list(range(count));ordered=[byindex[i] for i in order]
 if any(b['cycle']<=a['cycle'] or b['ordinal']<a['ordinal'] for a,b in zip(ordered,ordered[1:])):raise ValueError('Nonmonotonic trace history')
 if not ordered[-1]['event']&4 or any(r['event']&4 for r in ordered[:-1]):raise ValueError('First reject must terminate trace')
 return dict(session=first['session'],wrapped=first['wrapped'],rows=ordered,scope='Frozen finite queue-input event history; not PHY arrival/complete lifetime log. No CRC/checksum of transport is provided.')
