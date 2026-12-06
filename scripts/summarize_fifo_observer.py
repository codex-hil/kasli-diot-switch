#!/usr/bin/env python3
"""Summarize threshold samples, not exact FIFO occupancy maxima."""
import argparse,json,re
from pathlib import Path

def summarize(text):
 records={}
 for line in text.splitlines():
  match=re.search(r'FIFO_(CREDITS|STALL) (.+?): (committed_used=.*|max_completed_cycles=.*)',line)
  if not match:continue
  kind,path,values=match.groups()
  entry=records.setdefault(path,dict(credit_reports=0,overflow_reports=0,largest_reported_committed_words=0,largest_completed_stall_cycles=0))
  if kind=='CREDITS':
   fields=dict(re.findall(r'(\w+)=(\d+)',values))
   entry['credit_reports']+=1;entry['overflow_reports']+=int("overflow='1'" in values)
   entry['largest_reported_committed_words']=max(entry['largest_reported_committed_words'],int(fields['committed_used']))
   entry['depth_words']=int(fields['depth']);entry['word_bytes']=int(fields['word_bytes'])
  else:entry['largest_completed_stall_cycles']=max(entry['largest_completed_stall_cycles'],int(values.split('=')[1]))
 return dict(scope='Whole run including warmup. Threshold credit samples are not exact maxima; quantized returned credits, pending frame words excluded. Stalls report completed intervals only.',instances=records)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('log',type=Path);a=p.parse_args()
 print(json.dumps(summarize(a.log.read_text()),indent=2))
if __name__=='__main__':main()
