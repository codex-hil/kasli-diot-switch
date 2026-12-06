#!/usr/bin/env python3
"""Passive simulation-only MAC lookup trace. No entity/data-path changes."""
OBSERVER='''
observe_mac : process(clk)
    variable reports : natural := 0;
begin
    if rising_edge(clk) then
        if reset_p = '1' then
            reports := 0;
        elsif reports < 128 then
            if pkt_dst_rdy = '1' then
                report "MAC_PACKET port=" & integer'image(to_integer(unsigned(pkt_psrc)))
                    & " dst_last=" & integer'image(to_integer(unsigned(pkt_dst_mac(7 downto 0))));
                reports := reports + 1;
            end if;
            if find_src_rdy = '1' then
                report "MAC_SOURCE port=" & integer'image(to_integer(unsigned(find_psrc)))
                    & " src_last=" & integer'image(to_integer(unsigned(find_src_mac(7 downto 0))))
                    & " found=" & std_logic'image(find_src_ok)
                    & " accept=" & std_logic'image(learn_accept);
                reports := reports + 1;
            end if;
            if cfg_valid = '1' and cfg_ready = '1' then
                report "MAC_WRITE port=" & integer'image(to_integer(unsigned(cfg_pidx)))
                    & " src_last=" & integer'image(to_integer(unsigned(cfg_macaddr(7 downto 0))));
                reports := reports + 1;
            end if;
        end if;
    end if;
end process;
'''
def architecture_only(source):
    context=source[source.index('library ieee;'):source.index('entity mac_lookup is')]
    body=source.split('architecture mac_lookup of mac_lookup is',1)[1]
    head,tail=body.rsplit('end mac_lookup;',1)
    return context+'architecture mac_lookup_observed of mac_lookup is'+head+'\n'+OBSERVER+'\nend mac_lookup_observed;'+tail
