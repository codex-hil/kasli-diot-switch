set root [file normalize [file join [file dirname [info script]] ..]]
set label [lindex $argv 0]
set out $root/evidence/full-$label
cd $out
open_checkpoint synth.dcp
set_param general.maxThreads 4
# Source-audited PHY order:DIOT banks213,216,then panel SFP bank113.
set channels {GTPE2_CHANNEL_X0Y0 GTPE2_CHANNEL_X0Y1 GTPE2_CHANNEL_X0Y2 GTPE2_CHANNEL_X0Y3 GTPE2_CHANNEL_X0Y4 GTPE2_CHANNEL_X0Y5 GTPE2_CHANNEL_X0Y6 GTPE2_CHANNEL_X0Y7 GTPE2_CHANNEL_X1Y0 GTPE2_CHANNEL_X1Y1 GTPE2_CHANNEL_X1Y2 GTPE2_CHANNEL_X1Y3}
set commons {GTPE2_COMMON_X0Y0 GTPE2_COMMON_X0Y1 GTPE2_COMMON_X1Y0}
set refs {IBUFDS_GTE2_X0Y0 IBUFDS_GTE2_X0Y2 IBUFDS_GTE2_X1Y1}
set rp {AG20 H18 AG16}
set rn {AH20 G18 AH16}
for {set i 0} {$i<3} {incr i} {
 set port [get_ports -quiet [format {refp[%d]} $i]]
 if {[llength $port]} {
  set_property PACKAGE_PIN [lindex $rp $i] $port
  set_property PACKAGE_PIN [lindex $rn $i] [get_ports [format {refn[%d]} $i]]
 }
}
set gates [lsort -dictionary [get_cells -hier -filter {REF_NAME == GTPE2_CHANNEL}]]
set qs [lsort -dictionary [get_cells -hier -filter {REF_NAME == GTPE2_COMMON}]]
set ib [lsort -dictionary [get_cells -hier -filter {REF_NAME == IBUFDS_GTE2}]]
for {set i 0} {$i<[llength $gates]} {incr i} {set_property LOC [lindex $channels $i] [lindex $gates $i]}
for {set i 0} {$i<[llength $qs]} {incr i} {set_property LOC [lindex $commons $i] [lindex $qs $i]}
for {set i 0} {$i<[llength $ib]} {incr i} {set_property LOC [lindex $refs $i] [lindex $ib $i]}
report_property -file gt_cells.rpt [lindex $gates 0]
opt_design
place_design
phys_opt_design
route_design
report_utilization -file placed_route_utilization.rpt
report_timing_summary -report_unconstrained -file placed_route_timing.rpt
report_drc -file placed_route_drc.rpt
report_clock_utilization -file placed_route_clocks.rpt
write_checkpoint -force placed_route.dcp
