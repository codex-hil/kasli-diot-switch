#!/usr/bin/env python3
"""Generate a simulation-only FIFO clone with passive credit/stall observers."""
from pathlib import Path
import argparse

MARKER = '\nend fifo_packet;'
OBSERVER = '''
-- SIMULATION ONLY: passive observers; never use this clone for synthesis.
observe_credits : process(in_clk)
    variable peak_bin : natural := 0;
    variable used_words : natural := 0;
    variable current_bin : natural := 0;
begin
    if rising_edge(in_clk) then
        if reset_i = '1' then
            peak_bin := 0;
        else
            used_words := FIFO_DEPTH - free_words;
            current_bin := (8 * used_words) / FIFO_DEPTH;
            if current_bin > peak_bin or wr_ovrflow = '1' then
                report "FIFO_CREDITS " & fifo_packet'instance_name
                    & " committed_used=" & integer'image(used_words)
                    & " pending=" & integer'image(new_words)
                    & " depth=" & integer'image(FIFO_DEPTH)
                    & " word_bytes=" & integer'image(FIFO_BYTES)
                    & " overflow=" & std_logic'image(wr_ovrflow);
                peak_bin := current_bin;
            end if;
        end if;
    end if;
end process;

observe_stalls : process(out_clk)
    variable stalled : natural := 0;
    variable peak : natural := 0;
begin
    if rising_edge(out_clk) then
        if reset_o = '1' then
            stalled := 0;
            peak := 0;
        elsif out_valid_i = '1' and out_ready = '0' then
            stalled := stalled + 1;
        else
            if stalled > peak then
                peak := stalled;
                report "FIFO_STALL " & fifo_packet'instance_name
                    & " max_completed_cycles=" & integer'image(peak);
            end if;
            stalled := 0;
        end if;
    end if;
end process;
'''

def instrument(source):
    if not source.rstrip().endswith(MARKER.strip()) or 'architecture fifo_packet of fifo_packet is' not in source:
        raise ValueError('Expected one fifo_packet architecture terminator')
    head, tail = source.rsplit(MARKER, 1)
    return head + '\n' + OBSERVER + MARKER + tail

def architecture_only(source):
    """Retain cached entity identity when replacing its implementation."""
    context = source[source.index('library ieee;'):source.index('entity fifo_packet is')]
    architecture = instrument(source).split('architecture fifo_packet of fifo_packet is', 1)[1]
    return context + 'architecture fifo_packet_observed of fifo_packet is' + architecture.rsplit('end fifo_packet;', 1)[0] + 'end fifo_packet_observed;\n'

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    source = (root / 'adapters/satcat5/fifo_packet.vhd').read_text()
    args.output.write_text(instrument(source))

if __name__ == '__main__':
    main()
