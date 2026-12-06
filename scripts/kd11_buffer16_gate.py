"""Pure receipt gate for candidate synthesis; no tool launch or device access."""
import itertools
STATUS='PASS_NATIVE_GENERATOR_PORT_CORE_EGRESS_BURST_MECHANISM_NOT_HW_PHASE_REPLAY'
def validate(review):
 if review.get('status')!=STATUS or review.get('hardware_access') is not False:raise ValueError('Actual native fullfabric oracle required')
 expected=set(itertools.product((4,16),(0,30000),(7,8,9,10)));seen=set()
 for row in review.get('cases',[]):
  key=(row['kbytes'],row['step_ns'],row['port'])
  if key not in expected or key in seen:raise ValueError('Unexpected/duplicate native case')
  seen.add(key)
  if row['offered']!=7 or row['received']+row['overflow']!=7:raise ValueError('Native conservation failed')
  if key[0]==16 or key[1]:
   if row['received']!=7 or row['overflow']!=0:raise ValueError('Buffer/phase control failed')
  elif row['overflow']<=0:raise ValueError('Current4KiB burst mechanism absent')
 if seen!=expected:raise ValueError('Missing native case')
 return True
