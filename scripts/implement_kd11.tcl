# Offline KD11 implementation, no bitstream/HW. Args: immutable synth DCP, output.
if {[llength $argv]!=2} {error "Expected synthesis checkpoint and output directory"}
set root [file normalize [file join [file dirname [info script]] ..]]
set out [file normalize [lindex $argv 1]]
file mkdir $out
open_checkpoint [file normalize [lindex $argv 0]]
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
# Coherent mailbox bundles must settle before the destination samples them.
# Apply explicit physical bounds even for PLL-related virtual clocks.
source $root/scripts/kd11_mailbox_names.tcl
set bundles [dict create]
foreach cell [get_cells -hier -filter {NAME =~ *held_reg* && REF_NAME =~ FD*}] {
 set owner [kd11_mailbox_owner $cell]
 dict lappend bundles $owner $cell
}
if {[dict size $bundles]!=18} {error "Expected exactly18 coherent mailbox source bundles"}
set bounds_audit [open $out/mailbox-bounds.txt w]
puts $bounds_audit "MAILBOX_GROUPS [dict size $bundles]"
dict for {owner cells} $bundles {
 set starts [get_pins -of_objects $cells -filter {REF_PIN_NAME == Q}]
 set ends [all_fanout -flat -endpoints_only -from $starts]
 if {![llength $ends]} {error "No mailbox endpoints for $owner"}
 set_max_delay -datapath_only 5.0 -from $starts -to $ends
 set_bus_skew 4.0 -from $starts -to $ends
 puts $bounds_audit "OWNER $owner SOURCE_BITS [llength $starts] ENDPOINTS [llength $ends] MAX_DELAY_NS 5.0 SKEW_NS 4.0"
}
close $bounds_audit
puts "KD11_MAILBOX_BUNDLES [dict size $bundles]"
set_max_delay -datapath_only 8 -from [get_clocks ref125] -to [get_ports uart_tx]
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 2.5 [current_design]
report_clocks -file $out/input_clocks.rpt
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
puts "KD11_ROUTE_COMPLETE_NOT_TIMING_OR_HARDWARE_SIGNOFF"
