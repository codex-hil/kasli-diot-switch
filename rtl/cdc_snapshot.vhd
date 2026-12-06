-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;use ieee.std_logic_1164.all;use work.common_primitives.all;
entity cdc_snapshot is
 generic(WIDTH:positive);
 port(src_clk,dst_clk,reset_p:in std_logic;
 src_update:in std_logic;src_data:in std_logic_vector(WIDTH-1 downto 0);
 dst_data:out std_logic_vector(WIDTH-1 downto 0));
end;
architecture rtl of cdc_snapshot is
 signal sr,dr:std_logic;
 signal request_t,acknowledge_t,request_sync,acknowledge_sync:std_logic:='0';
 signal pending:std_logic:='0';
 signal held_data,received_data:std_logic_vector(WIDTH-1 downto 0):=(others=>'0');
 attribute switch_cdc_payload_src:boolean;
 attribute switch_cdc_payload_src of held_data:signal is true;
 attribute switch_cdc_payload_dst:boolean;
 attribute switch_cdc_payload_dst of received_data:signal is true;
begin
 src_reset:sync_reset generic map(HOLD_MIN=>0) port map(reset_p,sr,src_clk);
 dst_reset:sync_reset generic map(HOLD_MIN=>0) port map(reset_p,dr,dst_clk);
 req_sync:sync_buffer port map(request_t,request_sync,dst_clk,dr);
 ack_sync:sync_buffer port map(acknowledge_t,acknowledge_sync,src_clk,sr);
 -- Coalesce rapid updates; hold the transmitted bus unchanged until its ACK
 -- returns through two source flops. Capture is one source edge AFTER update,
 -- so an upstream snapshot register written at update is already stable.
 process(src_clk,sr) begin
 if sr='1' then request_t<='0';pending<='0';held_data<=(others=>'0');
 elsif rising_edge(src_clk) then
  if pending='1' and request_t=acknowledge_sync then
   held_data<=src_data;request_t<=not request_t;pending<='0';
  end if;
  if src_update='1' then pending<='1';end if;
 end if;end process;
 process(dst_clk,dr) begin
 if dr='1' then acknowledge_t<='0';received_data<=(others=>'0');
 elsif rising_edge(dst_clk) then
  if request_sync/=acknowledge_t then
   received_data<=held_data;acknowledge_t<=request_sync;
  end if;
 end if;end process;
 dst_data<=received_data;
end;
