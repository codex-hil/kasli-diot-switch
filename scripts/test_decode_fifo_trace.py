import copy,unittest
from decode_fifo_trace import decode,bulk
def words(index,cycle,event=1,session=1,transaction=None,count=2,cursor=2,wrapped=0):
 x=cycle|(134<<64)|(135<<80)|(index<<128)|(event<<160)|(index<<256)|(count<<262)|(cursor<<269)|(wrapped<<275)|(1<<277)|((index+1)<<288)|(index<<320)|(((index+1) if transaction is None else transaction)<<328)|(session<<360)
 return [(x>>(32*i))&0xffffffff for i in range(14)]
class Decode(unittest.TestCase):
 def test_complete(self):self.assertEqual([r['index'] for r in bulk([words(1,20,4),words(0,10)])['rows']],[0,1])
 def test_wrapped_history(self):
  replies=[]
  for index in range(64):
   rank=(index-7)%64
   w=words(index,rank+1,4 if rank==63 else 1,count=64,cursor=7,wrapped=1);w[4]=rank;replies.append(w)
  result=bulk(replies);self.assertTrue(result['wrapped']);self.assertEqual(result['rows'][0]['index'],7);self.assertEqual(result['rows'][-1]['index'],6)
 def test_reply_failures(self):
  for bit in (192,278,326,424):
   w=words(0,10);w[bit//32]|=1<<(bit%32)
   with self.subTest(bit=bit),self.assertRaises(ValueError):decode(w)
  for w in ([0]*14,[0]*13,[True]*14,words(2,1)):
   with self.assertRaises(ValueError):decode(w)
 def test_bulk_failures(self):
  a,b=words(0,10),words(1,20,4)
  for rows in ([a],[a,a],[a,words(1,20,4,session=2)],[a,words(1,20,4,transaction=1)],[a,words(1,5,4)],[a,words(1,20,1)],[words(0,10,4),b]):
   with self.assertRaises(ValueError):bulk(rows)
if __name__=='__main__':unittest.main()
