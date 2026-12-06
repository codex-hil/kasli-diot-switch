"""Version2 profile-catalog live wiring; no CLI or automatic HW admission."""
from kd09_disconnected_live import LiveCollector
from kd09_profiled_observation import ProfiledAdapter
from kd09_configured_profiles import catalog
class ProfiledCollector(LiveCollector):
 def adapter(self,quiet_check,observer):
  self.capability()
  return ProfiledAdapter(configured_profiles=lambda:catalog(('/etc/NetworkManager/system-connections','/run/NetworkManager/system-connections')),run=self.run,inventory=self.inventory,profiles=self.profiles,quiet_check=quiet_check,observer=observer,directory=self.directory)
