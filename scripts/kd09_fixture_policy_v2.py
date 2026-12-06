"""Version2 configuration-only verification with PRE_OPERATION profile catalog.
Version1, exact runtime guards and historical frozen verdicts remain unchanged.
"""
from kd09_profiled_observation import anchored
from kd09_fixture_policy import _local_only,specify
from kd09_configured_profiles import validate_activation
from ekf_static_review import compare_static
from plan_ekf_quiesce import NICS,fields

def baseline(obs):
 anchored(obs)
 if obs.get('catalog_phase') not in ('baseline1','baseline2'):raise ValueError('Catalog mustbeobserved beforeoperation')
 result=specify(obs['inventory'],obs['nm'])
 validate_activation(obs['configured_profiles'],obs['profiles'],obs['profiles'],obs['nm'])
 return result

def restored(before,after):
 errors=[];eligibility=None
 try:
  baseline(before);anchored(after)
  if after.get('catalog_phase') not in ('restored1','restored2'):raise ValueError('Postoperationobservation required')
  if before['configured_profiles']!=after['configured_profiles']:raise ValueError('Configuredcatalog changed')
  report=compare_static(before['inventory'],after['inventory'],before['nm'],after['nm'],before['profiles'],after['profiles']);errors+=report['errors']
  _local_only(after['inventory'])
  for n in NICS:
   if fields(after['nm'][n]['stdout']).get('GENERAL.STATE') not in ('30 (disconnected)','70 (connecting (getting IP configuration))','100 (connected)'):raise ValueError('UnreviewedNMstate')
  eligibility=validate_activation(before['configured_profiles'],before['profiles'],after['profiles'],after['nm'])
  if before['management']!=after['management']:raise ValueError('Management path changed')
 except (ValueError,KeyError,TypeError) as e:errors.append(str(e))
 return dict(status='PASS_CONFIGURATION_V2_PRECONFIGURED_PROFILE_BYTES' if not errors else 'FAIL_CONFIGURATION_V2_RETAIN_LEASES',errors=errors,profile_eligibility=eligibility,dynamic_changes=report['dynamic_changes'] if 'report' in locals() else {},exact_runtime_restored=False,scope='Onlyfuturecataloguedconfiguration-only transactions; notretroactive5swholePASS or runtime recreation')
