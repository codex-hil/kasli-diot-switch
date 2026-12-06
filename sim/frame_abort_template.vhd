library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use work.eth_frame_common.all;
entity frame_abort_tb is generic(W:positive:=1);end;
architecture tb of frame_abort_tb is
 type bytes_t is array(natural range<>) of std_logic_vector(7 downto 0);
 @CONSTANTS@
 function byte_at(id,idx:natural) return std_logic_vector is begin case id is
 @CASES@
 when others=>assert false severity failure;return x"00";end case;end;
 function length_of(id:natural) return natural is begin
 if id=7 or id=8 or id=9 then return 1518;else return 64;end if;end;
 function rejected(id:natural) return boolean is begin return id=1 or id=2 or id=3 or id=6 or id=8 or id=9;end;
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal di,dout:std_logic_vector(8*W-1 downto 0):=(others=>'0');
 signal iw,ia,ow:std_logic:='0';signal il,ol:integer range 0 to W:=0;
 signal result:frm_result_t;signal received:natural:=0;
begin
 clk<=not clk after 4 ns;
 u:entity work.eth_frame_check generic map(IO_BYTES=>W)
 port map(in_data=>di,in_nlast=>il,in_write=>iw,in_abort=>ia,
 out_data=>dout,out_nlast=>ol,out_write=>ow,out_result=>result,clk=>clk,reset_p=>rst);
 process(clk) variable frame,idx,validbytes:natural:=0;
 begin if rising_edge(clk) then
 if rst='1' then frame:=0;idx:=0;received<=0;
 elsif ow='1' then
 assert frame<12 report "Extra output frame" severity failure;
 if ol=0 then validbytes:=W;else validbytes:=ol;end if;
 for b in 0 to validbytes-1 loop
 assert idx<length_of(frame) severity failure;
 assert dout(8*(W-b)-1 downto 8*(W-b-1))=byte_at(frame,idx) report "Frame bytes changed by abort processing" severity failure;
 idx:=idx+1;
 end loop;
 if ol>0 then
 assert idx=length_of(frame) severity failure;
 if rejected(frame) then
 assert result.commit='0' and result.revert='1' and result.error='1' report "PHY abort/CRC did not reject entire frame" severity failure;
 else assert result.commit='1' and result.revert='0' and result.error='0' report "Good frame poisoned by previous abort or idle error" severity failure;
 end if;
 if frame=6 then assert result.reason=DROP_BADFCS report "Bad CRC lost diagnostic classification" severity failure;
 elsif rejected(frame) then assert result.reason=DROP_BADFRM report "PHY abort incorrectly classified as CRC failure" severity failure;end if;
 frame:=frame+1;idx:=0;received<=frame;
 else assert result.commit='0' and result.revert='0' severity failure;
 end if;
 end if;end if;end process;
 process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 variable word,remaining,validbytes:natural;
 begin
 for i in 0 to 3 loop tick;end loop;rst<='0';tick;
 -- Aborted unfinished frame, then reset before any LAST, must leave no history.
 iw<='1';ia<='1';di<=(others=>'0');il<=0;tick;iw<='0';rst<='1';
 for i in 0 to 9 loop tick;end loop;rst<='0';ia<='0';tick;
 for frame in 0 to 11 loop
 if frame=5 then iw<='0';ia<='1';il<=0;tick;ia<='0';end if;
 word:=0;remaining:=length_of(frame);
 while remaining>0 loop
  if frame=11 and word=W then iw<='0';ia<='1';il<=0;tick;ia<='0';end if;
  if remaining>W then validbytes:=W;il<=0;else validbytes:=remaining;il<=remaining;end if;
  di<=(others=>'0');
  for b in 0 to validbytes-1 loop di(8*(W-b)-1 downto 8*(W-b-1))<=byte_at(frame,word+b);end loop;
  ia<='0';
  if ((frame=1 or frame=9 or frame=6) and word=0)
   or (frame=2 and word<=length_of(frame)/2 and word+W>length_of(frame)/2)
   or ((frame=3 or frame=8) and remaining<=W) then ia<='1';end if;
  iw<='1';tick;word:=word+validbytes;remaining:=remaining-validbytes;
 end loop;
 end loop;
 iw<='0';ia<='0';il<=0;
 for i in 0 to 39 loop tick;end loop;
 assert received=12 report "Not all queued frame decisions arrived" severity failure;
 report "All tests completed.";wait;
 end process;
end;
