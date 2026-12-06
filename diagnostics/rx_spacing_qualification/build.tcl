# Paired OOC logical integration synthesis only. No I/O buffers, PCS/GTP or bitgen.
set root [file normalize [file dirname [info script]]]
set_param general.maxThreads 4
foreach enabled {false true} {
 set out $root/results/$enabled
 file mkdir $out
 create_project -in_memory -part xc7a200tffg1156-3
 foreach f [glob $root/source/reference/satcat5/src/vhdl/common/*.vhd] {
  if {[file tail $f] ni {switch_core.vhd fifo_priority.vhd switch_port_tx.vhd eth_statistics.vhd mac_core.vhd switch_port_rx.vhd tcam_table.vhd tcam_core.vhd fifo_smol_async.vhd fifo_packet.vhd eth_frame_check.vhd mac_lookup.vhd}} {add_files $f}
 }
 add_files [glob $root/source/adapters/satcat5/*.vhd]
 foreach f [glob $root/source/reference/satcat5/src/vhdl/xilinx/7series_*.vhd] {
  if {[file tail $f] ne "7series_sync.vhd"} {add_files $f}
 }
 add_files [glob $root/source/rtl/*.vhd]
 add_files $root/top.vhd
 update_compile_order -fileset sources_1
 synth_design -top rx_spacing_qualification_top -mode out_of_context -flatten_hierarchy none -generic RX_DIAGNOSTICS=$enabled
 create_clock -name sys_clk -period 8 [get_ports clk]
 foreach dir {rx tx} {
  for {set i 0} {$i<3} {incr i} {
   set port [format {%s_clk[%d]} $dir $i]
   create_clock -name ${dir}$i -period 8 [get_ports $port]
  }
 }
 # Keep crossings visible; no clock groups/waivers hide paths. No routed timing claim.
 source $root/source/scripts/cdc_constraints.tcl
 report_utilization -file $out/utilization.rpt
 report_utilization -hierarchical -file $out/hierarchical.rpt
 report_cdc -details -file $out/cdc.rpt
 write_checkpoint -force $out/synth.dcp
 set f [open $out/reset_ce.tsv w]
 puts $f "net\tconsumers\tstartpoints\tstartpoint_primitives"
 set nets [dict create]
 foreach c [get_cells -hier -filter {IS_SEQUENTIAL == 1 && (NAME =~ *spacing_on* || NAME =~ *spacing_enabled*)}] {
  foreach pin [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == CE}] {
   foreach net [get_nets -quiet -of_objects $pin] {dict lappend nets $net $c}
  }
 }
 dict for {net consumers} $nets {
  set starts [all_fanin -flat -startpoints_only -to [get_nets $net]]
  set refs {}
  foreach start $starts {
   set cell [get_cells -quiet -of_objects $start]
   if {[llength $cell]} {lappend refs "$start:[get_property REF_NAME $cell]"} else {lappend refs "$start:PORT"}
  }
  puts $f [join [list $net [llength $consumers] [join $starts ,] [join $refs ,]] "\t"]
 }
 close $f
 close_project
}
puts "PAIRED_RX_SPACING_LOGIC_SYNTHESIS_COMPLETE"
exit
