#!/usr/bin/env python3
"""Pure offline planner. Outputs reviewable operations; executes no commands."""
import argparse,json
from pathlib import Path
from ekf_nm_profiles import profile_records
NICS={'enp21s0':('00:c0:88:01:f6:40','0000:15:00.0'),'enp23s0':('00:c0:88:01:f6:42','0000:17:00.0'),'enp25s0':('00:c0:88:01:f6:44','0000:19:00.0')}
def fields(text):return dict(line.split(':',1) for line in text.splitlines() if ':' in line)
def make_plan(inventory,nm):
 if set(inventory.get('ports',{}))!=set(NICS):raise ValueError('Exact dedicated NIC set required')
 actions=[];profiles=[];settings=profile_records(nm)
 active=[fields(nm[n]['stdout']).get('GENERAL.CON-UUID') for n in NICS]
 active=[u for u in active if u]
 if len(active)!=len(set(active)) or set(active)!=set(settings):raise ValueError('Active profile map mismatch')
 for n,(mac,pci) in NICS.items():
  v=inventory['ports'][n];cmd=v['commands'];f=fields(nm[n]['stdout'])
  if nm[n].get('rc')!=0 or f.get('GENERAL.NM-MANAGED')!='yes' or f.get('GENERAL.AUTOCONNECT')!='yes':raise ValueError('Unknown runtime manager policy')
  def read(k):
   r=cmd[k]
   if r.get('rc')!=0:raise ValueError('Missing preflight '+k)
   return json.loads(r['stdout'])
  link=read('link')
  if len(link)!=1 or link[0]['address']!=mac or link[0].get('parentdev')!=pci or v['master'] is not None or v['sysfs']['flags']!='0x1003' or v['sysfs']['mtu']!='1500' or link[0].get('promiscuity')!=0 or link[0].get('xdp'):raise ValueError('Identity/link/master/XDP mismatch')
  if read('routes4') or read('filter_ingress') or read('filter_egress'):raise ValueError('Unexpected routes/filters')
  addresses=read('addresses')[0]['addr_info']
  if any(a.get('family')!='inet6' or a.get('scope')!='link' for a in addresses):raise ValueError('Unexpected address requiring explicit restoration')
  qdisc=read('qdisc')
  if sorted(q['kind'] for q in qdisc)!=['fq_codel']*4+['mq']:raise ValueError('Unknown queue topology')
  ip6=v['ipv6']
  if ip6!={'disable_ipv6':'0','autoconf':'1','accept_ra':'0'}:raise ValueError('Unsupported IPv6 baseline')
  for prop in ('autoconnect','managed'):
   actions.append(dict(device=n,kind='command',apply=['nmcli','--wait','5','device','set',n,prop,'no'],undo=['nmcli','--wait','5','device','set',n,prop,'yes'],readback_field='GENERAL.'+('NM-MANAGED' if prop=='managed' else 'AUTOCONNECT')))
  actions.append(dict(device=n,kind='sysctl',path='/proc/sys/net/ipv6/conf/'+n+'/disable_ipv6',apply='1',undo='0'))
  actions.append(dict(device=n,kind='command',apply=['ip','link','set','dev',n,'up'],undo=['ip','link','set','dev',n,'up'],readback='flags/carrier/PCI/MAC'))
  uuid=f.get('GENERAL.CON-UUID')
  if uuid:
   profile=settings[uuid]
   if profile.get('connection.uuid')!=uuid or profile.get('connection.interface-name')!=n or profile.get('ipv4.method')!='auto' or profile.get('ipv6.method')!='auto':raise ValueError('Unknown active profile')
   profiles.append(dict(device=n,uuid=uuid,policy='Restore manager/autoconnect first; verify original UUID eligible/activating. Do not create/modify profiles or require DHCP success.'))
 return dict(status='OFFLINE_REVIEW_PLAN_NOT_EXECUTABLE',actions=actions,profile_restoration=profiles,requirements=['Refresh inventory underall3leases before execution','Write+fsync intent journal BEFORE each action; timeout is ambiguous and requires readback','Rollback every attempted action in reverse; continue restoring other devices on error','Verify profile bytes unchanged, original policy/address expectations/queue/filter identity and freshPCS','Idle observation must be quiet before traffic; no arbitrary subtraction'],source='https://networkmanager.dev/docs/api/latest/nmcli.html')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('inventory',type=Path);p.add_argument('nm',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();j=make_plan(json.loads(a.inventory.read_text()),json.loads(a.nm.read_text()));a.output.write_text(json.dumps(j,indent=2)+'\n')
