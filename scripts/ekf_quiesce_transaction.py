"""Journaled lifecycle engine; no hardware executor is provided by this module."""
import copy,json,os,tempfile
from pathlib import Path
class Cancelled(RuntimeError):pass

def durable_write(path,state):
 path=Path(path);fd,temp=tempfile.mkstemp(prefix=path.name+'.',dir=path.parent)
 try:
  with os.fdopen(fd,'w') as stream:
   json.dump(state,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
  os.replace(temp,path)
  directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(directory)
  finally:os.close(directory)
 finally:
  if os.path.exists(temp):os.unlink(temp)

def run_transaction(plan,journal,apply,undo,verify_quiet,test,verify_restored,stop=lambda:False):
 """Callbacks must validate identity and bound I/O; this engine never runs commands.
 Failed/timed-out apply is ALWAYS included in rollback: its effect is ambiguous.
 Existing journals reject execution; independent verification decides restoration.
 """
 journal=Path(journal)
 # Reserve exclusively before any callback; do not overwrite another run's state.
 with journal.open('x') as stream:stream.write('{}\n');stream.flush();os.fsync(stream.fileno())
 state=dict(status='STARTING',plan=copy.deepcopy(plan),attempts=[],rollback=[],journal_errors=[])
 attempted=[];failed=False
 def persist():durable_write(journal,state)
 def log_safely():
  try:persist()
  except Exception as exc:state['journal_errors'].append(str(exc))
 def check_cancel():
  if stop():raise Cancelled('Cancellation requested')
 try:
  persist()
  for index,action in enumerate(plan['actions']):
   check_cancel();state['attempts'].append(dict(index=index,status='INTENT'))
   persist() # MUST succeed before invoking a mutation.
   attempted.append((index,action))
   apply(action)
   state['attempts'][-1]['status']='APPLIED';persist()
  check_cancel()
  if verify_quiet() is not True:raise RuntimeError('Quiet-state admission failed')
  check_cancel();state['test_result']=test()
  if state['test_result'].get('pass') is not True:raise RuntimeError('Bounded test failed')
  check_cancel()
 except BaseException as exc:
  failed=True;state['error']=type(exc).__name__+': '+str(exc)
 finally:
  state['status']='ROLLING_BACK';log_safely()
  for index,action in reversed(attempted):
   record=dict(index=index,status='UNDO_INTENT');state['rollback'].append(record);log_safely()
   try:undo(action);record['status']='UNDONE'
   except BaseException as exc:record.update(status='UNDO_FAILED',error=type(exc).__name__+': '+str(exc))
   log_safely()
  try:state['restoration_verified']=verify_restored() is True
  except BaseException as exc:state.update(restoration_verified=False,restoration_error=type(exc).__name__+': '+str(exc))
  if not state['restoration_verified'] or any(x['status']=='UNDO_FAILED' for x in state['rollback']):state['status']='FAIL_RESTORATION'
  elif state['journal_errors']:state['status']='FAIL_JOURNAL_RESTORED'
  else:state['status']='FAIL_TEST_RESTORED' if failed else 'PASS_CALLBACK_TRANSACTION_RESTORED'
  log_safely()
  if state['journal_errors'] and state['status']=='PASS_CALLBACK_TRANSACTION_RESTORED':state['status']='FAIL_JOURNAL_RESTORED'
 return state
