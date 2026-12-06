-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
-- Register-transaction sequencer, not a physical I2C master.
-- Commands are held until cmd_ready; responses arrive on a later edge.
-- status:00=OK,01=NACK,10=timeout,11=transport error. Shared reset with transport.
entity sfp_startup is
 generic(WAIT_LIMIT:positive:=1250000);
 port(clk,rst,start:in std_logic;
  cmd_valid:out std_logic;cmd_ready:in std_logic;
  cmd_addr:out std_logic_vector(6 downto 0);
  cmd_reg,cmd_data:out std_logic_vector(7 downto 0);
  cmd_has_reg,cmd_read:out std_logic;
  rsp_valid:in std_logic;rsp_status:in std_logic_vector(1 downto 0);
  rsp_data:in std_logic_vector(7 downto 0);
  busy,done,fault:out std_logic);
end;
architecture rtl of sfp_startup is
 type state_t is (IDLE,SEND_CMD,WAIT_RSP,FINISHED,FAILED);
 type phase_t is (MUX,PROBE,IOCON_A,IOCON_B,READ_LATCH,READ_DIR,SAFE_LATCH,SET_DIR,ENABLE_LATCH);
 type bytes_t is array(0 to 3) of std_logic_vector(7 downto 0);
 signal state:state_t:=IDLE;
 signal phase:phase_t:=MUX;
 signal index:natural range 0 to 3:=0;
 signal pca:std_logic_vector(1 downto 0):="00";
 signal latches,dirs:bytes_t:=(others=>(others=>'0'));
 signal iocon:std_logic_vector(7 downto 0):=(others=>'0');
 signal timer:natural range 0 to WAIT_LIMIT-1:=0;
begin
 cmd_valid<='1' when state=SEND_CMD else '0';
 busy<='1' when state=SEND_CMD or state=WAIT_RSP else '0';
 done<='1' when state=FINISHED else '0';fault<='1' when state=FAILED else '0';
 process(phase,index,pca,latches,dirs)
 variable addr,regnum:natural;
 begin
  if pca(index/2)='1' then addr:=16#74#+index/2;else addr:=16#20#+index/2;end if;
  regnum:=0;cmd_read<='1';cmd_has_reg<='1';cmd_data<=(others=>'0');
  case phase is
  when MUX=>addr:=16#70#;cmd_has_reg<='0';cmd_read<='0';cmd_data<=x"08";
  when PROBE=>if pca(index/2)='0' then regnum:=16#05#;else regnum:=6;end if;
  when IOCON_A=>regnum:=16#0A#;
  when IOCON_B=>regnum:=16#0B#;
  when READ_LATCH|SAFE_LATCH|ENABLE_LATCH=>
   if pca(index/2)='1' then regnum:=2+index mod 2;else regnum:=16#14#+index mod 2;end if;
   if phase/=READ_LATCH then
    cmd_read<='0';
    if phase=SAFE_LATCH or index=3 then cmd_data<=latches(index) or x"02";
    else cmd_data<=latches(index) and x"FD";end if;
   end if;
  when READ_DIR|SET_DIR=>
   if pca(index/2)='1' then regnum:=6+index mod 2;else regnum:=index mod 2;end if;
   if phase=SET_DIR then cmd_read<='0';cmd_data<=dirs(index) and x"FD";end if;
  end case;
  cmd_addr<=std_logic_vector(to_unsigned(addr,7));cmd_reg<=std_logic_vector(to_unsigned(regnum,8));
 end process;
 process(clk,rst)
 begin
  if rst='1' then
   state<=IDLE;phase<=MUX;index<=0;pca<="00";timer<=0;
   latches<=(others=>(others=>'0'));dirs<=(others=>(others=>'0'));iocon<=(others=>'0');
  elsif rising_edge(clk) then
   case state is
   when IDLE=>if start='1' then state<=SEND_CMD;end if;
   when SEND_CMD=>
    if cmd_ready='1' then timer<=0;state<=WAIT_RSP;
    elsif timer=WAIT_LIMIT-1 then state<=FAILED;
    else timer<=timer+1;end if;
   when WAIT_RSP=>
    if rsp_valid='1' then
     timer<=0;
     if rsp_status="01" and phase=PROBE and pca(index/2)='0' then
      pca(index/2)<='1';state<=SEND_CMD;
     elsif rsp_status/="00" then state<=FAILED;
     else
      state<=SEND_CMD;
      case phase is
      when MUX=>phase<=PROBE;index<=0;
      when PROBE=>
       if pca(index/2)='0' then
        -- In BANK1 register05 is IOCON and must have BANK bit7 set.
        -- In BANK0 it is GPINTENB; rejecting bit7 also fails closed if used.
        if rsp_data(7)='1' then state<=FAILED;else phase<=IOCON_A;end if;
       elsif index=0 then index<=2;
       else index<=0;phase<=READ_LATCH;end if;
      when IOCON_A=>
       if rsp_data(7)='1' then state<=FAILED;else iocon<=rsp_data;phase<=IOCON_B;end if;
      when IOCON_B=>
       if rsp_data/=iocon then state<=FAILED;
       elsif index=0 then index<=2;phase<=PROBE;
       else index<=0;phase<=READ_LATCH;end if;
      when READ_LATCH=>latches(index)<=rsp_data;
       if index=3 then index<=0;phase<=READ_DIR;else index<=index+1;end if;
      when READ_DIR=>dirs(index)<=rsp_data;
       if index=3 then index<=0;phase<=SAFE_LATCH;else index<=index+1;end if;
      when SAFE_LATCH=>
       if index=3 then index<=0;phase<=SET_DIR;else index<=index+1;end if;
      when SET_DIR=>
       if index=3 then index<=0;phase<=ENABLE_LATCH;else index<=index+1;end if;
      when ENABLE_LATCH=>if index=3 then state<=FINISHED;else index<=index+1;end if;
      end case;
     end if;
    elsif timer=WAIT_LIMIT-1 then state<=FAILED;
    else timer<=timer+1;end if;
   when FINISHED|FAILED=>null; -- No automatic retries or extra writes.
   end case;
  end if;
 end process;
end;
