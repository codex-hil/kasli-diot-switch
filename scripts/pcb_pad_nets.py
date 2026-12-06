"""Read original Altium pad/net assignments (no board writes)."""
import json,struct,sys
from pathlib import Path
import olefile

def extract(path):
 p=olefile.OleFileIO(path)
 def props(group):
  b=p.openstream(group+'/Data').read();i=0;res=[]
  while i<len(b):
   l=struct.unpack_from('<I',b,i)[0];i+=4;t=b[i:i+l].decode('latin1');i+=l
   res.append(dict(x.split('=',1) for x in t.strip('|\0').split('|') if '=' in x))
  return res
 nets=props('Nets6');cs=props('Components6');b=p.openstream('Pads6/Data').read();i=0;rows=[]
 while i<len(b):
  assert b[i]==2,(i,b[i]);i+=1;parts=[]
  for j in range(6):
   l=struct.unpack_from('<I',b,i)[0];i+=4;parts.append(b[i:i+l]);i+=l
  core=parts[4];net=struct.unpack_from('<H',core,3)[0];comp=struct.unpack_from('<H',core,7)[0]
  rows.append({'component_index':comp,'net':None if net==65535 else nets[net]['NAME'],'ref':None if comp==65535 else cs[comp].get('SOURCEDESIGNATOR'),'sheet':None if comp==65535 else cs[comp].get('SOURCEHIERARCHICALPATH'),'pin':parts[0][1:1+parts[0][0]].decode('latin1')})
 return rows
if __name__=='__main__':
 print(json.dumps(extract(sys.argv[1]),indent=2))
