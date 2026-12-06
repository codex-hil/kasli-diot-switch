"""Versioned profile-catalog observations; no CLI or hardware auto-admission."""
import re
from kd09_disconnected_io import DisconnectedAdapter
from ekf_quiesce_transaction import durable_write

def anchored(obs):
 if obs.get('catalog_version')!=1 or not isinstance(obs.get('configured_profiles'),dict):raise ValueError('Versionedconfiguredcatalog required')
 for uuid,c in obs['configured_profiles'].items():
  if not isinstance(c,dict) or not re.fullmatch(r'[0-9a-f]{64}',c.get('sha256','')) or obs['profiles'].get(c.get('path'))!=c['sha256']:raise ValueError('Catalog/filehash snapshot race or mismatch')
 return True
class ProfiledAdapter(DisconnectedAdapter):
 def __init__(self,*,configured_profiles,**kwargs):super().__init__(**kwargs);self.configured_profiles=configured_profiles
 def observe(self,label):
  r=super().observe(label)
  r.update(catalog_version=1,catalog_phase=label,configured_profiles=self.configured_profiles())
  anchored(r);durable_write(self.directory/(label+'.json'),r);return r
