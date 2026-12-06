# Isolated offline KD11 synthesis only. Never writes a bitstream or accesses HW.
set root [file normalize [file join [file dirname [info script]] ..]]
set out $root/evidence/kd11-synthesis
file mkdir $out
cd $out
set_param general.maxThreads 4
create_project -in_memory -part xc7a200tffg1156-3
set_property XPM_LIBRARIES {XPM_CDC} [current_project]
foreach f [glob $root/reference/satcat5/src/vhdl/common/*.vhd] {
 if {[file tail $f] ni {switch_core.vhd fifo_priority.vhd switch_port_tx.vhd eth_statistics.vhd mac_core.vhd switch_port_rx.vhd tcam_table.vhd tcam_core.vhd fifo_smol_async.vhd fifo_packet.vhd eth_frame_check.vhd mac_lookup.vhd}} {add_files $f}
}
add_files [glob $root/adapters/satcat5/*.vhd]
foreach f [glob $root/reference/satcat5/src/vhdl/xilinx/7series_*.vhd] {
 if {[file tail $f] ne "7series_sync.vhd"} {add_files $f}
}
add_files [glob $root/rtl/*.vhd]
foreach f [glob -nocomplain $root/build/kd11-diagnostic-v1/*.init] {file copy -force $f $out}
read_verilog $root/build/kd11-diagnostic-v1/kd11_diagnostic.v
update_compile_order -fileset sources_1
synth_design -top kd11_diagnostic
report_utilization -file $out/synth_utilization.rpt
report_utilization -hierarchical -file $out/synth_hierarchical.rpt
report_clock_utilization -file $out/synth_clocks.rpt
report_drc -file $out/synth_drc.rpt
write_checkpoint -force $out/synth.dcp
puts "KD11_SYNTHESIS_COMPLETE_NOT_IMPLEMENTED_OR_HARDWARE"
