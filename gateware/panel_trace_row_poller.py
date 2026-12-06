"""Optional device8 single-row collector; no top/UART/hardware admission yet."""
from migen import *
class PanelTraceRowPoller(Module):
 def __init__(self,timeout=1250000,port_index=0):
  if type(port_index) is not int or port_index not in range(3):raise ValueError('Physical panel trace port0..2 required')
  if type(timeout) is not int or timeout<128:raise ValueError('Bounded timeout>=128 required')
  self.start=Signal();self.requested_index=Signal(6);self.index=Signal(6)
  self.busy=Signal();self.valid=Signal();self.completed=Signal();self.error=Signal(3)
  self.data=Signal(448);self.session=Signal(64);self.transaction=Signal(32)
  self.cyc=Signal();self.stb=Signal();self.we=Signal();self.adr=Signal(18);self.dat_w=Signal(32);self.sel=Signal(4);self.dat_r=Signal(32);self.ack=Signal();self.err=Signal()
  idx=Signal(6);word=Signal(max=14);response=Signal(32);low=Signal(32);session=Signal(64);base_low=Signal(24);base_tid=Signal(32)
  shadow=Array(Signal(32,name=f'trace_word{i}') for i in range(14))
  tid=Cat(shadow[10][8:32],shadow[11][:8]);echo=Cat(shadow[11][8:32],shadow[12],shadow[13][:8])
  timer=Signal(max=timeout+1);expired=Signal()
  self.comb += [expired.eq(timer==timeout),self.sel.eq(15)]
  self.sync += [self.completed.eq(0),If(self.busy,If(timer<timeout,timer.eq(timer+1))).Else(timer.eq(0))]
  self.submodules.fsm=fsm=FSM(reset_state='IDLE');self.comb += self.busy.eq(~fsm.ongoing('IDLE'))
  def fail(code):return [NextValue(self.error,code),NextState('FAILED')]
  def act(name,*actions):fsm.act(name,If(expired,*fail(2)).Else(*actions))
  def transfer(name,reg,write,value,nextstate):
   act(name,self.cyc.eq(1),self.stb.eq(1),self.we.eq(write),self.adr.eq(8192+32*port_index+reg),self.dat_w.eq(value),If(self.err,*fail(1)).Elif(self.ack,NextValue(response,self.dat_r),NextState(name+'_GAP')))
   act(name+'_GAP',NextState(nextstate))
  fsm.act('IDLE',If(self.start,NextValue(idx,self.requested_index),NextValue(self.valid,0),NextValue(self.error,0),NextState('STATUS')))
  transfer('STATUS',0,False,0,'CHECK_STATUS')
  act('CHECK_STATUS',If(response[3]|response[7],*fail(4)).Elif(response[0],NextState('STATUS')).Elif(response[2],NextState('TOKEN_LO')).Else(NextState('BEGIN')))
  transfer('BEGIN',0,True,1,'STATUS')
  transfer('TOKEN_LO',2,False,0,'SAVE_LO');act('SAVE_LO',NextValue(low,response),NextState('TOKEN_HI'))
  transfer('TOKEN_HI',3,False,0,'SAVE_TOKEN');act('SAVE_TOKEN',NextValue(session,Cat(low,response)),NextState('BASE_LO'))
  transfer('BASE_LO',18,False,0,'SAVE_BASE');act('SAVE_BASE',NextValue(base_low,response[8:32]),NextState('BASE_HI'))
  transfer('BASE_HI',19,False,0,'SAVE_BASE_TID');act('SAVE_BASE_TID',NextValue(base_tid,Cat(base_low,response[:8])),NextState('FORMAT'))
  transfer('FORMAT',4,False,0,'CHECK_FORMAT');act('CHECK_FORMAT',If(response!=0x10000,*fail(3)).Else(NextState('COUNT')))
  transfer('COUNT',5,False,0,'CHECK_COUNT');act('CHECK_COUNT',If(response!=14,*fail(3)).Else(NextState('INDEX')))
  transfer('INDEX',1,True,idx,'READ');transfer('READ',0,True,2,'WAIT')
  transfer('WAIT',0,False,0,'CHECK_WAIT')
  act('CHECK_WAIT',If(response[3]|response[7]|~response[2],*fail(4)).Elif(response[0],NextState('WAIT')).Elif(response[4:7]!=0,*fail(5)).Elif(response[1],NextValue(word,0),NextState('DATA')).Else(NextState('WAIT')))
  transfer('DATA',8+word,False,0,'SAVE_DATA')
  act('SAVE_DATA',NextValue(shadow[word],response),If(word==13,NextState('FINAL_LO')).Else(NextValue(word,word+1),NextState('DATA')))
  transfer('FINAL_LO',2,False,0,'CHECK_LO');act('CHECK_LO',If(response!=session[:32],*fail(4)).Else(NextState('FINAL_HI')))
  transfer('FINAL_HI',3,False,0,'CHECK_HI');act('CHECK_HI',If(response!=session[32:],*fail(4)).Else(NextState('FINAL_STATUS')))
  transfer('FINAL_STATUS',0,False,0,'PUBLISH')
  act('PUBLISH',If((response&0xff)!=6,*fail(4)).Elif((session==0)|(echo!=session)|(tid==0)|(tid==base_tid)|(shadow[10][:6]!=idx)|(shadow[10][6:8]!=0)|(shadow[8][:6]!=idx)|~shadow[8][21]|shadow[8][20]|(shadow[8][22:]!=0)|(shadow[6]!=0)|(shadow[7]!=0)|(shadow[13][8:]!=0)|(shadow[9]==0)|(shadow[8][6:13]==0)|(shadow[8][6:13]>64)|(~shadow[8][19]&((idx>=shadow[8][6:13])|(shadow[8][13:19]!=shadow[8][6:12])))|(shadow[8][19]&(shadow[8][6:13]!=64)),*fail(4)).Else(NextValue(self.data,Cat(*shadow)),NextValue(self.index,idx),NextValue(self.session,session),NextValue(self.transaction,tid),NextValue(self.valid,1),NextValue(self.completed,1),NextState('IDLE')))
  fsm.act('FAILED',NextValue(self.valid,0),NextValue(self.completed,1),NextState('IDLE'))
