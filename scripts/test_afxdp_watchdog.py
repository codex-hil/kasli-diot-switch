#!/usr/bin/env python3
"""Offline fault controls: no BPF sockets, network or board access."""
import json,sys,unittest,signal,threading,os
from unittest.mock import patch
from run_afxdp_probe import lifecycle,watch,sequence_result,post_attach_ready
EMPTY=dict(ifindex=7,prog_id=0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0)
class Lifecycle(unittest.TestCase):
    def run_case(self,owner='42 7',attached=42,cleanup_ok=True,zero=True):
        state=EMPTY.copy();calls=[]
        def launch():
            state.update(prog_id=attached,drv_prog_id=attached)
            return dict(rc=0,timeout=False,interrupted=False,output='OWNERSHIP_CANDIDATE '+owner+'\n'+json.dumps(dict(status='PASS_RX_PROBE',zero_copy=zero,cleanup_ok=True)))
        def cleanup(pid):
            calls.append(pid)
            if pid==state['drv_prog_id'] and cleanup_ok:state.update(EMPTY)
            return dict(rc=0 if cleanup_ok else 1)
        return lifecycle(lambda:state.copy(),launch,cleanup),calls
    def test_sequence_admission(self):
        good=dict(sequence_status='PASS_SEQUENCES',expected=100,unique=100,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0,foreign=7)
        self.assertTrue(sequence_result([good],100))
        for key in ('missing','duplicates','reordered','invalid_sequence','wrong_source','malformed_frames'):
            self.assertFalse(sequence_result([dict(good,**{key:1})],100))
        for records in ([],[good,good],[dict(good,unique=99)],[dict(good,sequence_status='FAIL')],[dict(good,missing=False)]):self.assertFalse(sequence_result(records,100))
        self.assertFalse(sequence_result([good],101))
    def test_missing_sequence_record_cannot_pass(self):
        output='{"status":"PASS_RX_PROBE","zero_copy":true,"cleanup_ok":true}'
        result=lifecycle(lambda:EMPTY.copy(),lambda:dict(rc=0,timeout=False,interrupted=False,output=output),lambda _:None,expected=100)
        self.assertEqual(result['status'],'FAIL_TEST_RESTORED');self.assertFalse(result['sequence_validation_pass'])
    def test_sequence_lifecycle_success(self):
        score=dict(sequence_status='PASS_SEQUENCES',expected=10,unique=10,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0)
        final=dict(status='PASS_RX_PROBE',zero_copy=True,cleanup_ok=True)
        output=json.dumps(score)+'\n'+json.dumps(final)
        result=lifecycle(lambda:EMPTY.copy(),lambda:dict(rc=0,timeout=False,interrupted=False,output=output),lambda _:None,expected=10)
        self.assertEqual(result['status'],'PASS_SEQUENCES_NOT_THROUGHPUT')
    def test_missing_readiness_cannot_pass(self):
        output='{"status":"PASS_RX_PROBE","zero_copy":true,"cleanup_ok":true}'
        result=lifecycle(lambda:EMPTY.copy(),lambda:dict(rc=0,timeout=False,interrupted=False,output=output),lambda _:None,require_ready=True)
        self.assertEqual(result['status'],'FAIL_TEST_RESTORED')
    def test_second_window_admission_bounds(self):
        good=dict(rc=0,timeout=False,interrupted=False)
        self.assertTrue(post_attach_ready(good,True,False,15_000_000_000,8_000_000_000))
        for r,alive,cancel,end,now in [(dict(good,rc=1),True,False,15_000_000_000,8_000_000_000),(dict(good,timeout=True),True,False,15_000_000_000,8_000_000_000),(good,False,False,15_000_000_000,8_000_000_000),(good,True,True,15_000_000_000,8_000_000_000),(good,True,False,15_000_000_000,12_000_000_000),(good,True,False,None,8_000_000_000)]:
            self.assertFalse(post_attach_ready(r,alive,cancel,end,now))
    def test_owned_cleanup(self):
        result,calls=self.run_case();self.assertEqual(calls,[42]);self.assertEqual(result['status'],'PASS_MODE_PROBE_NOT_THROUGHPUT')
    def test_foreign_replacement(self):
        result,calls=self.run_case(attached=99);self.assertEqual(calls,[42]);self.assertEqual(result['after_cleanup']['drv_prog_id'],99);self.assertEqual(result['status'],'FAIL_RESTORATION')
    def test_bad_owner(self):
        for owner in ('42 8','0 7','malformed','42 7\nOWNERSHIP_CANDIDATE 43 7'):
            result,calls=self.run_case(owner=owner);self.assertEqual(calls,[]);self.assertEqual(result['status'],'FAIL_RESTORATION')
    def test_cleanup_failure(self):self.assertEqual(self.run_case(cleanup_ok=False)[0]['status'],'FAIL_RESTORATION')
    def test_copy_rejected(self):self.assertEqual(self.run_case(zero=False)[0]['status'],'FAIL_TEST_RESTORED')
    def test_existing_rejected(self):
        def forbidden(*args):self.fail('must not launch or detach')
        self.assertEqual(lifecycle(lambda:dict(EMPTY,drv_prog_id=99),forbidden,forbidden)['status'],'REJECT_EXISTING_OR_UNKNOWN_XDP')
    def test_inspection_failure_reported(self):
        calls=[0]
        def inspect():
            calls[0]+=1
            if calls[0]>1:raise RuntimeError('inspection unavailable')
            return EMPTY.copy()
        result=lifecycle(inspect,lambda:dict(rc=1,output='',timeout=False,interrupted=False),lambda _:None)
        self.assertEqual(result['status'],'FAIL_RESTORATION_UNKNOWN')
    def test_initial_inspection_timeout(self):
        def inspect():raise TimeoutError('control deadline')
        def forbidden(*args):self.fail('must not launch/cleanup')
        self.assertEqual(lifecycle(inspect,forbidden,forbidden)['status'],'REJECT_INSPECTION_FAILED')
    def test_launch_failure_verified_empty(self):
        def launch():raise OSError('spawn failed')
        result=lifecycle(lambda:EMPTY.copy(),launch,lambda _:self.fail('no owned program'))
        self.assertEqual(result['status'],'FAIL_TEST_RESTORED');self.assertIn('launch_error',result)
    def test_failed_inspect_still_guarded_cleanup(self):
        state=EMPTY.copy();calls=[];reads=[0]
        def inspect():
            reads[0]+=1
            if reads[0]==2:raise TimeoutError('query deadline')
            return state.copy()
        def launch():
            state.update(prog_id=42,drv_prog_id=42)
            return dict(rc=1,timeout=True,interrupted=False,output='OWNERSHIP_CANDIDATE 42 7\n')
        def cleanup(pid):calls.append(pid);state.update(EMPTY);return dict(rc=0)
        result=lifecycle(inspect,launch,cleanup)
        self.assertEqual(calls,[42]);self.assertEqual(result['status'],'FAIL_TEST_RESTORED')
    def test_cancel_request_stops_child(self):
        with open('/dev/null') as lease:
            result=watch([sys.executable,'-c','import time;time.sleep(30)'],lease.fileno(),1,grace=.1,stop=lambda:True)
        self.assertTrue(result['interrupted']);self.assertLess(result['rc'],0)
    def test_forced_kill_retains_ownership(self):
        code="import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);print('OWNERSHIP_CANDIDATE 42 7',flush=True);time.sleep(30)"
        with open('/dev/null') as lease:result=watch([sys.executable,'-c',code],lease.fileno(),.2,grace=.1)
        self.assertTrue(result['timeout']);self.assertEqual(result['rc'],-9);self.assertIn('OWNERSHIP_CANDIDATE 42 7',result['output'])
    def test_interrupt_terminates_child(self):
        with open('/dev/null') as lease, patch('selectors.EpollSelector.select',side_effect=KeyboardInterrupt):
            result=watch([sys.executable,'-c','import time;time.sleep(30)'],lease.fileno(),1,grace=.1)
        self.assertTrue(result['interrupted']);self.assertLess(result['rc'],0)
    def test_real_sigterm_deferred_until_cleanup(self):
        cancelled=[False]
        def handler(signum,frame):cancelled[0]=True
        previous=signal.signal(signal.SIGTERM,handler)
        timer=threading.Timer(.1,lambda:os.kill(os.getpid(),signal.SIGTERM))
        try:
            timer.start()
            with open('/dev/null') as lease:
                result=watch([sys.executable,'-c','import time;time.sleep(30)'],lease.fileno(),2,grace=.1,stop=lambda:cancelled[0])
            self.assertTrue(cancelled[0]);self.assertTrue(result['interrupted']);self.assertLess(result['rc'],0)
        finally:timer.join();signal.signal(signal.SIGTERM,previous)
    def test_readiness_callback_once(self):
        calls=[]
        code="import time;print('OWNERSHIP_CANDIDATE 42 7',flush=True);print('READY_ZERO_COPY',flush=True);time.sleep(.05);print('READY_ZERO_COPY',flush=True)"
        with open('/dev/null') as lease:
            result=watch([sys.executable,'-c',code],lease.fileno(),1,on_ready=lambda alive,deadline:calls.append(alive()))
        self.assertEqual(calls,[True]);self.assertEqual(result['rc'],0);self.assertIsNone(result['ready_error'])
    def test_readiness_failure_kills_owned_child(self):
        def reject(alive,deadline):raise RuntimeError('PCS not ready')
        code="import time;print('OWNERSHIP_CANDIDATE 42 7',flush=True);print('READY_ZERO_COPY',flush=True);time.sleep(30)"
        with open('/dev/null') as lease:result=watch([sys.executable,'-c',code],lease.fileno(),1,grace=.1,on_ready=reject)
        self.assertEqual(result['ready_error'],'PCS not ready');self.assertLess(result['rc'],0);self.assertIn('OWNERSHIP_CANDIDATE 42 7',result['output'])
    def test_no_marker_no_admission(self):
        with open('/dev/null') as lease:
            result=watch([sys.executable,'-c',"print('unrelated output')"],lease.fileno(),1,on_ready=lambda *_:self.fail('must not admit'))
        self.assertFalse(result['ready_called'])
    def test_attached_finish_ack(self):
        r,w=os.pipe()
        try:
            code="import os;print('RX_FINISHED_ATTACHED',flush=True);assert os.read("+str(r)+",1)==b'A'"
            with open('/dev/null') as lease:
                result=watch([sys.executable,'-c',code],lease.fileno(),1,on_finish=lambda alive:os.write(w,b'A'),pass_fds=(r,))
            self.assertTrue(result['finish_called']);self.assertIsNone(result['finish_error']);self.assertEqual(result['rc'],0)
        finally:os.close(r);os.close(w)
    def test_attached_finish_failure_terminates(self):
        def reject(alive):raise RuntimeError('Snapshot failed')
        with open('/dev/null') as lease:
            result=watch([sys.executable,'-c',"import time;print('RX_FINISHED_ATTACHED',flush=True);time.sleep(30)"],lease.fileno(),1,grace=.1,on_finish=reject)
        self.assertEqual(result['finish_error'],'Snapshot failed');self.assertLess(result['rc'],0)
    def test_normal_child(self):
        with open('/dev/null') as lease:result=watch([sys.executable,'-c',"print('done')"],lease.fileno(),1)
        self.assertEqual(result['rc'],0);self.assertFalse(result['timeout']);self.assertEqual(result['output'],'done\n')
if __name__=='__main__':unittest.main(verbosity=2)
