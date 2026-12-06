set root [file normalize [file join [file dirname [info script]] ..]]
set n [lindex $argv 0]
set input_label [lindex $argv 1]
if {$input_label eq ""} {set input_label $n}
set out $root/evidence/full-$n
file mkdir $out
cd $out
set threads [lindex $argv 2]
if {$threads eq ""} {set threads 4}
exec python3 $root/scripts/source_manifest.py $input_label $out/source_manifest.json $threads
set snapshot $out/source_snapshot
create_project -in_memory -part xc7a200tffg1156-3
set_param general.maxThreads $threads
foreach f [glob $root/reference/satcat5/src/vhdl/common/*.vhd] {
 if {[file tail $f] ni {switch_core.vhd fifo_priority.vhd switch_port_tx.vhd eth_statistics.vhd mac_core.vhd switch_port_rx.vhd tcam_table.vhd tcam_core.vhd fifo_smol_async.vhd fifo_packet.vhd eth_frame_check.vhd mac_lookup.vhd}} {add_files $f}
}
add_files [glob $snapshot/adapters/satcat5/*.vhd]
foreach f [glob $root/reference/satcat5/src/vhdl/xilinx/7series_*.vhd] {
 if {[file tail $f] ne "7series_sync.vhd"} {add_files $f}
}
add_files [glob $snapshot/rtl/*.vhd]
foreach f [glob -nocomplain $snapshot/build/full-$input_label/*.init] {file copy -force $f $out}
read_verilog $snapshot/build/full-$input_label/switch_top.v
update_compile_order -fileset sources_1
if {[string match *real $n]} {
 synth_design -top switch_top
} else {synth_design -top switch_top -mode out_of_context}
create_clock -name sys -period 8 [get_ports clk]
foreach p [get_ports -filter {NAME =~ refp*}] {create_clock -name $p -period 8 $p}
# GTP recovered clocks are independent roots; Vivado cannot infer them from serial data.
foreach pin [get_pins -hier -filter {REF_PIN_NAME == RXOUTCLK || REF_PIN_NAME == TXOUTCLK}] {
 create_clock -name [string map {/ _} $pin] -period 16 $pin
}
source $snapshot/scripts/cdc_constraints.tcl
report_utilization -file synth_utilization.rpt
report_utilization -hierarchical -file synth_hierarchical.rpt
write_checkpoint -force synth.dcp
if {[lindex $argv 3] eq "synth-only"} {exit}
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
