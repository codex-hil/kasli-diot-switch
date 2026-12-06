set root [file normalize [file join [file dirname [info script]] ..]]
set n [lindex $argv 0]
set out $root/evidence/full-$n
cd $out
open_checkpoint synth.dcp
set_param general.maxThreads 4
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
if {[string match *real $n]} {
 set rp {AG20 H18 AG16};set rn {AH20 G18 AH16}
 for {set i 0} {$i<3} {incr i} {
  set port [get_ports -quiet [format {refp[%d]} $i]]
  set neg [get_ports -quiet [format {refn[%d]} $i]]
  if {$i==0 && ![llength $port]} {set port [get_ports -quiet refp];set neg [get_ports -quiet refn]}
  if {[llength $port]} {
   set_property PACKAGE_PIN [lindex $rp $i] $port
   set_property PACKAGE_PIN [lindex $rn $i] $neg
  }
 }
}
if {[string match *real $n]} {
 set ch {GTPE2_CHANNEL_X0Y0 GTPE2_CHANNEL_X0Y1 GTPE2_CHANNEL_X0Y2 GTPE2_CHANNEL_X0Y3 GTPE2_CHANNEL_X0Y4 GTPE2_CHANNEL_X0Y5 GTPE2_CHANNEL_X0Y6 GTPE2_CHANNEL_X0Y7 GTPE2_CHANNEL_X1Y0 GTPE2_CHANNEL_X1Y1 GTPE2_CHANNEL_X1Y2 GTPE2_CHANNEL_X1Y3}
 set co {GTPE2_COMMON_X0Y0 GTPE2_COMMON_X0Y1 GTPE2_COMMON_X1Y0}
 set ir {IBUFDS_GTE2_X0Y0 IBUFDS_GTE2_X0Y2 IBUFDS_GTE2_X1Y1}
 foreach {kind sites} [list GTPE2_CHANNEL $ch GTPE2_COMMON $co IBUFDS_GTE2 $ir] {
  set i 0
  foreach cell [lsort -dictionary [get_cells -hier -filter "REF_NAME == $kind"]] {
   set_property LOC [lindex $sites $i] $cell
   incr i
  }
 }
}
opt_design
place_design
write_checkpoint -force placed.dcp
phys_opt_design
route_design
report_utilization -file route_utilization.rpt
report_timing_summary -report_unconstrained -file route_timing.rpt
report_drc -file route_drc.rpt
report_clock_utilization -file route_clocks.rpt
write_checkpoint -force route.dcp
