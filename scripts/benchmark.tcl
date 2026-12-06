set root [file normalize [file join [file dirname [info script]] ..]]
set kind [lindex $argv 0]
set n [lindex $argv 1]
set width [lindex $argv 2]
if {$width eq ""} {set width 16}
set out $root/evidence/${kind}-${n}-${width}
file mkdir $out
cd $out
set_param general.maxThreads 4
create_project -in_memory -part xc7a200tffg1156-3
if {$kind in {satcat5 satcat5_a7}} {
 add_files [glob $root/reference/satcat5/src/vhdl/common/*.vhd]
 add_files [glob $root/reference/satcat5/src/vhdl/xilinx/7series_*.vhd]
 add_files $root/scripts/bench_satcat5.vhd
 update_compile_order -fileset sources_1
 synth_design -top bench_satcat5 -mode out_of_context -generic N=$n -generic W=$width
 set clockport clk
} elseif {$kind eq "corundum"} {
 read_verilog [glob $root/reference/ethernet-switch/rtl/*.v]
 read_verilog [glob $root/reference/ethernet-switch/lib/verilog-axis/rtl/*.v]
 synth_design -top switch -mode out_of_context -generic RADIX=$n -generic AXIS_DATA_WIDTH=$width -generic AXIS_KEEP_WIDTH=[expr {$width/8}] -generic AXIS_ID_ENABLE=0 -generic AXIS_USER_ENABLE=0 -generic AXIS_DEST_ENABLE=0 -generic AXIS_USER_WIDTH=1
 set clockport clk
} elseif {$kind eq "axis_ram"} {
 read_verilog [glob $root/reference/verilog-axis/rtl/*.v]
 synth_design -top axis_ram_switch -mode out_of_context -generic S_COUNT=$n -generic M_COUNT=$n -generic S_DATA_WIDTH=8 -generic M_DATA_WIDTH=8 -generic S_KEEP_ENABLE=0 -generic M_KEEP_ENABLE=0 -generic RAM_PIPELINE=2 -generic FIFO_DEPTH=4096 -generic SPEEDUP=$width
 set clockport clk
} elseif {$kind eq "mcjtag"} {
 foreach f [glob $root/reference/eth_switch/hdl/*.v] {
 if {[file tail $f] ne "channel_in.v"} {read_verilog $f}
 }
 read_verilog $root/adapters/mcjtag/channel_in.v
 synth_design -top eth_switch -mode out_of_context -generic PORT_NUM=$n -generic ADDR_WIDTH=6 -generic CRC_CHECK=1
 set clockport aclk
} else {error "Unknown kind $kind"}
create_clock -name core -period 8 [get_ports $clockport]
if {$kind in {satcat5 satcat5_a7}} {
 foreach p [get_ports {rx_clk[*] tx_clk[*]}] {create_clock -name $p -period 8 $p}
}
report_utilization -file synth_utilization.rpt
report_utilization -hierarchical -file synth_hierarchical.rpt
write_checkpoint -force synth.dcp
set f [open metadata.txt w]
puts $f "tool=[version -short]\npart=xc7a200tffg1156-3\nkind=$kind\nports=$n\nwidth=$width\nscope=OOC fabric only; excludes PCS/MAC/GTP/registers/CPU DMA"
close $f
opt_design
place_design
phys_opt_design
route_design
report_utilization -file route_utilization.rpt
report_timing_summary -report_unconstrained -file route_timing.rpt
report_clock_utilization -file route_clocks.rpt
report_drc -file route_drc.rpt
write_checkpoint -force route.dcp
