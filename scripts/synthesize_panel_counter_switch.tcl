# Board-panel prototype. Offline synthesis, no programming.
set root [file normalize [file join [file dirname [info script]] ..]]
set label panel3-switch-v3
if {[llength $argv]} {set label [lindex $argv 0]}
if {![regexp {^panel3-switch-v3(-w(8|16))?$} $label]} {error "Invalid panel build label"}
set out $root/evidence/$label
file mkdir $out
cd $out
create_project -in_memory -part xc7a200tffg1156-3
set_param general.maxThreads 4
foreach f [glob $root/reference/satcat5/src/vhdl/common/*.vhd] {
 if {[file tail $f] ni {switch_core.vhd fifo_priority.vhd switch_port_tx.vhd eth_statistics.vhd mac_core.vhd switch_port_rx.vhd tcam_table.vhd tcam_core.vhd fifo_smol_async.vhd fifo_packet.vhd eth_frame_check.vhd mac_lookup.vhd}} {add_files $f}
}
add_files [glob $root/adapters/satcat5/*.vhd]
foreach f [glob $root/reference/satcat5/src/vhdl/xilinx/7series_*.vhd] {
 if {[file tail $f] ne "7series_sync.vhd"} {add_files $f}
}
add_files [glob $root/rtl/*.vhd]
foreach f [glob -nocomplain $root/build/$label/*.init] {file copy -force $f $out}
read_verilog $root/build/$label/panel_diagnostic.v
update_compile_order -fileset sources_1
synth_design -top panel_diagnostic
report_utilization -file $out/synth_utilization.rpt
report_utilization -hierarchical -file $out/synth_hierarchical.rpt
write_checkpoint -force $out/synth.dcp
