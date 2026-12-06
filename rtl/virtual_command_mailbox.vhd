-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- One coherent command outstanding. Source accepts valid/ready once per beat.
-- Shared reset cancels outstanding commands, including with stopped clocks.
-- Payload held until destination acceptance returns through the ACK synchronizer.
library ieee;
use ieee.std_logic_1164.all;
entity virtual_command_mailbox is
 generic(WIDTH:positive:=256;RESET_HELD:boolean:=true;DST_KEEP:string:="FALSE");
 port(src_clk,dst_clk,reset_p:in std_logic;
  src_data:in std_logic_vector(WIDTH-1 downto 0);src_valid:in std_logic;src_ready:out std_logic;
  dst_data:out std_logic_vector(WIDTH-1 downto 0);dst_valid:out std_logic;dst_ready:in std_logic);
end entity;
architecture rtl of virtual_command_mailbox is
 signal destination_storage:std_logic_vector(WIDTH-1 downto 0):=(others=>'0');
 attribute DONT_TOUCH:string;
 attribute DONT_TOUCH of destination_storage:signal is DST_KEEP;
 signal sr,dr:std_logic:='1';
 signal req,ack,pending:std_logic:='0';
 signal req_sync,ack_sync:std_logic_vector(1 downto 0):="00";
 signal held:std_logic_vector(WIDTH-1 downto 0):=(others=>'0');
 attribute ASYNC_REG:string;
 attribute ASYNC_REG of req_sync,ack_sync:signal is "TRUE";
 attribute switch_cdc_payload_src:boolean;
 attribute switch_cdc_payload_src of held:signal is true;
begin
 assert DST_KEEP="FALSE" or DST_KEEP="TRUE" severity failure;
 dst_data<=destination_storage;
 src_ready<='1' when sr='0' and ack_sync(1)=req else '0';
 dst_valid<=pending and not dr;
 source_reset:entity work.kd11_xpm_reset generic map(HOLD_MIN=>0)
  port map(in_reset_p=>reset_p,out_reset_p=>sr,out_clk=>src_clk);
 destination_reset:entity work.kd11_xpm_reset generic map(HOLD_MIN=>0)
  port map(in_reset_p=>reset_p,out_reset_p=>dr,out_clk=>dst_clk);
 process(src_clk,sr) begin
  if sr='1' then req<='0';ack_sync<="00";
  elsif rising_edge(src_clk) then
   ack_sync<=ack_sync(0)&ack;
   if src_valid='1' and ack_sync(1)=req then req<=not req;end if;
  end if;
 end process;
 process(dst_clk,dr) begin
  if dr='1' then ack<='0';req_sync<="00";pending<='0';destination_storage<=(others=>'0');
  elsif rising_edge(dst_clk) then
   req_sync<=req_sync(0)&req;
   if pending='1' then
    if dst_ready='1' then pending<='0';ack<=req_sync(1);end if;
   elsif req_sync(1)/=ack then
    destination_storage<=held;pending<='1';
   end if;
  end if;
 end process;
 reset_storage:if RESET_HELD generate
 process(src_clk,sr) begin
  if sr='1' then held<=(others=>'0');
  elsif rising_edge(src_clk) then
   if src_valid='1' and ack_sync(1)=req then held<=src_data;end if;
  end if;
 end process;
 end generate;
 retained_storage:if not RESET_HELD generate
 process(src_clk) begin
  if rising_edge(src_clk) then
   if sr='0' and src_valid='1' and ack_sync(1)=req then held<=src_data;end if;
  end if;
 end process;
 end generate;
end architecture;
