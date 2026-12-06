import copy,unittest
from afxdp_sustained_plan import SUSTAINED_PAIRS
from replay_kd09_ack_phase import replay
class Replay(unittest.TestCase):
 def data(self):
  order=[d for _,d in SUSTAINED_PAIRS];owners={n:41+i for i,n in enumerate(order)};indexes={n:5+i for i,n in enumerate(order)};checks=[];acks={}
  for i,d in enumerate(order):
   checks.append(dict(valid=True,acknowledged=sorted(order[:i]),started_ns=i*10+1,ended_ns=i*10+2,states={n:dict(ifindex=indexes[n],prog_id=0 if j<i else owners[n],drv_prog_id=0 if j<i else owners[n],skb_prog_id=0,hw_prog_id=0) for j,n in enumerate(order)}));acks[d]=dict(owner=owners[d],now_ns=i*10+3)
  return checks,acks,owners,indexes
 def test_normal_detaches(self):self.assertEqual(replay(*self.data())['ack_count'],3)
 def test_pending_detach_foreign_history_time_rejected(self):
  for fault in ('pending','foreign','history','time'):
   c,a,o,i=self.data();n=SUSTAINED_PAIRS[-1][1]
   if fault=='pending':c[0]['states'][n].update(prog_id=0,drv_prog_id=0)
   if fault=='foreign':c[1]['states'][SUSTAINED_PAIRS[0][1]].update(prog_id=99,drv_prog_id=99)
   if fault=='history':c[1]['acknowledged']=[]
   if fault=='time':a[SUSTAINED_PAIRS[0][1]]['now_ns']=0
   with self.subTest(fault=fault),self.assertRaises(ValueError):replay(c,a,o,i)
if __name__=='__main__':unittest.main()
