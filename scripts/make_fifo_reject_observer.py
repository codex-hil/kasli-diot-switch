#!/usr/bin/env python3
"""Passive simulation-only classification at the actual commit safety test."""
from make_fifo_observer import architecture_only
REJECT='''
observe_reject : process(in_clk)
begin
 if rising_edge(in_clk) then
  if reset_i='0' and in_write='1' and wr_next_word='1'
    and in_last_commit='1' and wr_preflag='0'
    and (wr_safe_dat='0' or wr_safe_pkt='0') then
   report "FIFO_REJECT " & fifo_packet'instance_name
    & " data_safe=" & std_logic'image(wr_safe_dat)
    & " packet_safe=" & std_logic'image(wr_safe_pkt)
    & " sticky_data_fault=" & std_logic'image(wr_preover)
    & " free_words=" & integer'image(free_words)
    & " pending_words=" & integer'image(new_words)
    & " allocating_words=" & integer'image(wr_words);
  end if;
 end if;
end process;
'''
def detailed(source):
 clone=architecture_only(source)
 marker='end fifo_packet_observed;'
 assert clone.count(marker)==1
 return clone.replace(marker,REJECT+marker)
