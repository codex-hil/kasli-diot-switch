"""Legacy capture imports without deploying any new KD09 dependency; no I/O."""
import ast,os,subprocess,sys,tempfile,shutil
from pathlib import Path
r=Path(__file__).resolve().parents[1];scripts=r/'scripts'
with tempfile.TemporaryDirectory() as tmp:
 out=Path(tmp);queue=[scripts/'capture_panel_counters.py',scripts/'panel_counter_window.py'];seen=set()
 while queue:
  source=queue.pop()
  if source in seen:continue
  seen.add(source);shutil.copyfile(source,out/source.name)
  for node in ast.walk(ast.parse(source.read_text())):
   if isinstance(node,ast.ImportFrom) and node.module:
    dep=scripts/(node.module+'.py')
    if dep.exists() and dep.stem not in ('rx_spacing_window','decode_panel_rx_spacing'):queue.append(dep)
 assert not (out/'rx_spacing_window.py').exists() and not (out/'decode_panel_rx_spacing.py').exists()
 env=dict(os.environ);env.pop('PYTHONPATH',None)
 code="import capture_panel_counters,sys;assert 'decode_panel_rx_spacing' not in sys.modules;assert 'rx_spacing_window' not in sys.modules"
 subprocess.run([sys.executable,'-c',code],cwd=tmp,env=env,check=True)
print('PASS legacy deployment imports with no KD09 decoder/window files; explicit9-only lazy dependencies')
