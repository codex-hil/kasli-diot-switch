"""Closed offline admission/accounting for staged KD09 single-source traffic.
No process/device access. Existing native binaries/profiles remain immutable.
"""
PROFILES={'kd09-single-1s-20k':20000,'kd09-single-5s-20k':100000,'kd09-single-80k-100k':100000,'kd09-single-800k-80k-10s':800000,'kd09-single-60b-100k-80k':100000,'kd09-single-512b-100k-80k':100000}
NATIVE_SHA='8587f347ced96fee1416e42578a4980674c201b9f6df7331b1bb77e7aa8633b6'
def integer(v):
 if type(v) is not int or v<0:raise ValueError('Nonnegative integer required')
 return v

def plan(name,*,reviewed_1s=False):
 if name not in PROFILES:raise ValueError('Closed profile required')
 if name!='kd09-single-1s-20k' and reviewed_1s is not True:raise ValueError('Reviewed prerequisite required for extended profile normalization; separate stage gates apply')
 count=PROFILES[name]
 pps=80000 if name in ('kd09-single-80k-100k','kd09-single-800k-80k-10s','kd09-single-60b-100k-80k','kd09-single-512b-100k-80k') else 20000
 return dict(profile=name,source='enp23s0',destination='enp21s0',source_bank=2,count=count,size=60 if name=='kd09-single-60b-100k-80k' else 512 if name=='kd09-single-512b-100k-80k' else 1514,requested_pps=pps,nominal_offered_ns=count*1_000_000_000//pps,native_receive_ms=35000 if count==800000 else 20000,native_ack_ms=10000,software_ack_guard_ns=9_000_000_000,native_sha256=NATIVE_SHA)

def admit(p,*,now_ns,deadline_ns,owned,observed_owner,baseline_settled,queue,native_sha256):
 if p!=plan(p.get('profile'),reviewed_1s=True):raise ValueError('Changed closed plan')
 for v in (now_ns,deadline_ns,owned,observed_owner):integer(v)
 if not owned or owned!=observed_owner or baseline_settled is not True or type(queue) is not int or queue not in (1,2) or native_sha256!=NATIVE_SHA:raise ValueError('Owner/baseline/queue/native admission failed')
 # Offered time +2s host allowance,1s drain,4s final snapshot,300ms reserve.
 required=p['nominal_offered_ns']+7_300_000_000
 if now_ns+required>deadline_ns:raise ValueError('Insufficient unchanged receive window')
 return dict(status='OFFLINE_ADMITTED_NOT_HW_AUTHORIZATION',owned=owned,deadline_ns=deadline_ns,latest_generator_end_ns=deadline_ns-5_300_000_000,generator_timeout_ns=p['nominal_offered_ns']+2_000_000_000)

def grade(p,*,generator,receiver,rx_delta,tx_delta,source_bank,link_reset_clean):
 if p!=plan(p.get('profile'),reviewed_1s=True):raise ValueError('Changed closed plan')
 for key in ('count','size','requested_pps'):
  if type(generator.get(key)) is not int or generator[key]!=p[key]:raise ValueError('Generator tuple mismatch')
 for key in ('started_ns','ended_ns','sent'):integer(generator.get(key))
 elapsed=generator['ended_ns']-generator['started_ns']
 # Minimum observed duration prevents a short burst being called sustained.
 # +/-5% lower allowance is an explicit host-duration criterion, not wire timing.
 if generator['sent']!=p['count'] or not p['nominal_offered_ns']*95//100<=elapsed<=p['nominal_offered_ns']+2_000_000_000:raise ValueError('Generator count/duration failed')
 required={'expected','unique','missing','duplicates','reordered','invalid_sequence','wrong_source','malformed_frames'}
 if set(receiver)!=required:raise ValueError('Complete receiver sequence counters required')
 for v in receiver.values():integer(v)
 if receiver['expected']!=p['count'] or receiver['unique']!=p['count'] or any(receiver[k] for k in required-{'expected','unique'}):raise ValueError('Not lossless sequence accounting')
 if not isinstance(rx_delta,list) or not isinstance(tx_delta,list) or len(rx_delta)!=3 or len(tx_delta)!=3:raise ValueError('Three-port deltas required')
 for v in rx_delta+tx_delta:integer(v)
 if source_bank!=p['source_bank'] or type(source_bank) is not int or rx_delta[source_bank]<p['count'] or any(tx_delta) or link_reset_clean is not True:raise ValueError('Ingress/overflow/link/reset failed')
 background=sum(rx_delta)-p['count']
 if not 0<=background<=16:raise ValueError('Background exceeds unchanged bound')
 return dict(status='PASS_OFFLINE_LOSSLESS_SUSTAINED_ACCOUNTING',count=p['count'],generator_elapsed_ns=elapsed,unattributed_ingress=background,scope='Requires separate raw counter/native/owner/CRC/NIC/cleanup replay; host elapsed time is not measured wire pacing')
