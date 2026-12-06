# Offline, constrained candidate implementation. Never emits a bitstream.
set root [file normalize [file join [file dirname [info script]] ..]]
set label panel3-switch-v3
if {[llength $argv]} {set label [lindex $argv 0]}
if {![regexp {^panel3-switch-v3(-w(8|16))?$} $label]} {error "Invalid panel build label"}
set out $root/evidence/$label
open_checkpoint $out/synth.dcp
set_param general.maxThreads 4
set_property PACKAGE_PIN AG16 [get_ports refp]
set_property PACKAGE_PIN AH16 [get_ports refn]
set_property PACKAGE_PIN T10 [get_ports uart_tx]
set_property IOSTANDARD LVCMOS25 [get_ports uart_tx]
set_property DRIVE 4 [get_ports uart_tx]
set_property SLEW SLOW [get_ports uart_tx]
set pins {{AN17 AP17 AJ17 AK17} {AN15 AP15 AL16 AM16} {AL14 AM14 AJ15 AK15}}
for {set i 0} {$i<3} {incr i} {
 foreach sig {txp txn rxp rxn} pin [lindex $pins $i] {
  set_property PACKAGE_PIN $pin [get_ports [format {%s[%d]} $sig $i]]
 }
}
set channels [lsort -dictionary [get_cells -hier -filter {REF_NAME == GTPE2_CHANNEL}]]
if {[llength $channels]!=3} {error "Expected exactly three panel transceivers"}
for {set i 0} {$i<3} {incr i} {set_property LOC GTPE2_CHANNEL_X1Y$i [lindex $channels $i]}
set_property LOC GTPE2_COMMON_X1Y0 [get_cells -hier -filter {REF_NAME == GTPE2_COMMON}]
set_property LOC IBUFDS_GTE2_X1Y1 [get_cells -hier -filter {REF_NAME == IBUFDS_GTE2}]
create_clock -name ref125 -period 8 [get_ports refp]
foreach pin [get_pins -hier -filter {REF_PIN_NAME == RXOUTCLK || REF_PIN_NAME == TXOUTCLK}] {
 create_clock -name [string map {/ _} $pin] -period 16 $pin
}
source $root/scripts/cdc_constraints.tcl
# UART is asynchronous at the receiver. This bounds FPGA register-to-pad delay;
# it is not a synchronous external-device setup/hold requirement.
set_max_delay -datapath_only 8 -from [get_clocks ref125] -to [get_ports uart_tx]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 2.5 [current_design]
opt_design
place_design
phys_opt_design
route_design
report_utilization -file $out/route_utilization.rpt
report_timing_summary -report_unconstrained -file $out/route_timing.rpt
report_bus_skew -file $out/bus_skew.rpt
report_cdc -details -file $out/cdc_details.rpt
report_drc -file $out/route_drc.rpt
report_methodology -file $out/methodology.rpt
report_clock_utilization -file $out/clock_utilization.rpt
report_exceptions -ignored -file $out/ignored_exceptions.rpt
write_checkpoint -force $out/route.dcp
