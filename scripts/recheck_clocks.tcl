set label [lindex $argv 0]
if {$label eq ""} {set label 2-pads-real}
set out evidence/full-$label
open_checkpoint $out/route.dcp
create_clock -name sys -period 8 [get_ports clk]
foreach p [get_ports -filter {NAME =~ refp*}] {create_clock -name $p -period 8 $p}
# GTP recovered clocks are independent roots; Vivado cannot infer them from serial data.
foreach pin [get_pins -hier -filter {REF_PIN_NAME == RXOUTCLK || REF_PIN_NAME == TXOUTCLK}] {
 create_clock -name [string map {/ _} $pin] -period 16 $pin
}
# Streams cross domains through SatCat5 FIFOs / LiteEth CDC synchronizers.
set groups [list -group [get_clocks sys]]
foreach c [get_clocks -filter {IS_GENERATED == 0 && NAME != sys}] {
 lappend groups -group [get_clocks -include_generated_clocks $c]
}
eval set_clock_groups -asynchronous $groups
report_timing_summary -report_unconstrained -file $out/recovered_clock_timing.rpt
report_clock_interaction -file $out/clock_interaction.rpt
report_cdc -file $out/cdc.rpt
