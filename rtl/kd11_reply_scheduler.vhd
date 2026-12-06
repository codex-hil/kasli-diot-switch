-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- SYS-domain single outstanding receipt -> endpoint delivery -> fresh snapshot.
-- Status0 means snapshot available, not command success; status1 means timeout.
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity kd11_reply_scheduler is
 generic(TIMEOUT_CYCLES:positive:=1000000);
 port(clk,reset:in std_logic;dispatch_valid:in std_logic;dispatch_ready:out std_logic;
  dispatch_lane:in unsigned(2 downto 0);dispatch_transaction:in unsigned(31 downto 0);dispatch_host:in std_logic_vector(47 downto 0);
  command_ready,snapshot_busy,snapshot_completed:in std_logic_vector(7 downto 0);
  snapshot_generation:in std_logic_vector(255 downto 0);snapshot_data:in std_logic_vector(17919 downto 0);snapshot_request:out std_logic_vector(7 downto 0);
  reply_valid:out std_logic;reply_ready:in std_logic;
  reply_lane:out unsigned(2 downto 0);reply_transaction,reply_generation:out unsigned(31 downto 0);
  reply_host:out std_logic_vector(47 downto 0);reply_status:out std_logic_vector(7 downto 0);reply_snapshot:out std_logic_vector(2239 downto 0));
end entity;
architecture rtl of kd11_reply_scheduler is
 type state_t is(IDLE,WAIT_BUSY,WAIT_DELIVERY,WAIT_SNAPSHOT_IDLE,WAIT_SNAPSHOT,REPLY);
 signal state:state_t:=IDLE;signal selected:natural range 0 to 7:=0;signal elapsed:natural range 0 to TIMEOUT_CYCLES:=0;
 type selectors_t is array(0 to 69) of std_logic_vector(7 downto 0);
 signal word_select:selectors_t:=(others=>(others=>'0'));
 -- Preserve physical register copies: each one-hot bit drives only32data bits.
 attribute DONT_TOUCH:string;attribute DONT_TOUCH of word_select:signal is "TRUE";
 signal stored_snapshot:std_logic_vector(2239 downto 0):=(others=>'0');
 signal published:std_logic_vector(69 downto 0):=(others=>'0');
 attribute DONT_TOUCH of published:signal is "TRUE";
begin
 masked_words:for w in 0 to 69 generate
  reply_snapshot(32*w+31 downto 32*w)<=stored_snapshot(32*w+31 downto 32*w) when published(w)='1' else (others=>'0');
 end generate;
 dispatch_ready<='1' when state=IDLE and reset='0' else '0';reply_valid<='1' when state=REPLY and reset='0' else '0';
 process(clk) is variable word:std_logic_vector(31 downto 0);begin if rising_edge(clk) then
  snapshot_request<=(others=>'0');
  if reset='1' then state<=IDLE;elapsed<=0;selected<=0;reply_lane<=(others=>'0');reply_transaction<=(others=>'0');
   reply_generation<=(others=>'0');reply_host<=(others=>'0');reply_status<=(others=>'0');published<=(others=>'0');
  elsif state=IDLE then
   if dispatch_valid='1' then
    for w in 0 to 69 loop
     for p in 0 to 7 loop
      if dispatch_lane=to_unsigned(p,3) then word_select(w)(p)<='1';else word_select(w)(p)<='0';end if;
     end loop;
    end loop;
    selected<=to_integer(dispatch_lane);reply_lane<=dispatch_lane;reply_transaction<=dispatch_transaction;reply_host<=dispatch_host;
    reply_generation<=(others=>'0');published<=(others=>'0');reply_status<=x"00";elapsed<=0;state<=WAIT_BUSY;
   end if;
  elsif state=REPLY then if reply_ready='1' then state<=IDLE;end if;
  elsif elapsed=TIMEOUT_CYCLES-1 then
   reply_status<=x"01";reply_generation<=(others=>'0');published<=(others=>'0');state<=REPLY;
  else
   elapsed<=elapsed+1;
   case state is
    when WAIT_BUSY=>if command_ready(selected)='0' then state<=WAIT_DELIVERY;end if;
    when WAIT_DELIVERY=>if command_ready(selected)='1' then state<=WAIT_SNAPSHOT_IDLE;end if;
    when WAIT_SNAPSHOT_IDLE=>if snapshot_busy(selected)='0' then snapshot_request(selected)<='1';state<=WAIT_SNAPSHOT;end if;
    when WAIT_SNAPSHOT=>if snapshot_completed(selected)='1' then
     reply_generation<=unsigned(snapshot_generation(32*selected+31 downto 32*selected));
     for w in 0 to 69 loop
      word:=(others=>'0');
      for p in 0 to 7 loop
       if word_select(w)(p)='1' then word:=word or snapshot_data(2240*p+32*w+31 downto 2240*p+32*w);end if;
      end loop;
      stored_snapshot(32*w+31 downto 32*w)<=word;published(w)<='1';
     end loop;
     state<=REPLY;
    end if;
    when others=>null;
   end case;
  end if;
 end if;end process;
end architecture;
