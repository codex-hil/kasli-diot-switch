set root [file normalize [file join [file dirname [info script]] ..]]
set n [lindex $argv 0]
set w [lindex $argv 1]
set out $root/evidence/system-gmii-$n-$w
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
update_compile_order -fileset sources_1
synth_design -top switch_system -mode out_of_context -generic P=$n -generic W=$w
create_clock -name sys -period 8 [get_ports clk]
foreach p [get_ports {rx_clk[*] tx_clk[*]}] {create_clock -name $p -period 8 $p}
report_utilization -file synth_utilization.rpt
report_utilization -hierarchical -file synth_hierarchical.rpt
write_checkpoint -force synth.dcp
opt_design
place_design
phys_opt_design
route_design
report_utilization -file route_utilization.rpt
report_timing_summary -report_unconstrained -file route_timing.rpt
report_drc -file route_drc.rpt
