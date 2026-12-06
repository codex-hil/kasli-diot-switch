#!/usr/bin/env python3
"""Passive, bounded TCAM index traces for simulation only."""
TABLE='''
observe_table : process(clk)
    variable reports : natural := 0;
begin
 if rising_edge(clk) then
  if reset_p = '1' then reports := 0;
  elsif reports < 128 then
   if cfg_wren = '1' then
    report "TCAM_ACCEPT key_last=" & integer'image(to_integer(unsigned(cfg_search(7 downto 0))))
      & " requested=" & integer'image(cfg_index)
      & " payload_index=" & integer'image(to_integer(cfg_ivec))
      & " payload=" & integer'image(to_integer(unsigned(cfg_result)))
      & " rejected=" & std_logic'image(cfg_reject_i);
    reports := reports + 1;
   end if;
   if tcam_next = '1' then
    report "TCAM_FIND key_last=" & integer'image(to_integer(unsigned(tcam_search(7 downto 0))))
      & " index=" & integer'image(tcam_tidx) & " found=" & std_logic'image(tcam_found);
    reports := reports + 1;
   end if;
  end if;
 end if;
end process;
'''
CORE='''
observe_core : process(clk)
    variable reports : natural := 0;
begin
 if rising_edge(clk) then
  if reset_p = '1' then reports := 0;
  elsif reports < 128 and cfg_valid = '1' and cfg_ready_i = '1' then
   report "TCAM_CORE key_last=" & integer'image(to_integer(unsigned(cfg_data(7 downto 0))))
     & " requested=" & integer'image(cfg_index)
     & " recommended=" & integer'image(repl_index)
     & " match_index=" & integer'image(match_index)
     & " found=" & std_logic'image(match_found)
     & " execute=" & std_logic'image(cfg_exec);
   reports := reports + 1;
  end if;
 end if;
end process;
'''
def architecture_only(source,name):
    observer={'tcam_core':CORE,'tcam_table':TABLE}[name]
    context=source[:source.index('entity '+name+' is')].rsplit('library ieee;',1)[1]
    body=source.split('architecture '+name+' of '+name+' is',1)[1]
    head,tail=body.rsplit('end '+name+';',1)
    return 'library ieee;'+context+'architecture '+name+'_observed of '+name+' is'+head+'\n'+observer+'\nend '+name+'_observed;'+tail
