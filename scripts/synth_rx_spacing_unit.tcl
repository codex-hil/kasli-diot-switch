# Standalone synthesis check only; not subsystem implementation or timing signoff.
set_param general.maxThreads 4
read_vhdl rx_spacing_monitor.vhd
synth_design -top rx_spacing_monitor -part xc7a200tffg1156-3 -mode out_of_context
create_clock -name rxclk -period 8.000 [get_ports clk]
report_utilization -file utilization.rpt
report_timing_summary -check_timing_verbose -file estimated_postsynth_timing.rpt
set f [open scope.txt w]
puts $f "Component only: rx_spacing_monitor / default1526-byte length /64-bit interval /one port."
puts $f "Vivado [version -short], XC7A200T FFG1156-3,4threads, synthesis only."
puts $f "No CSR/mailbox/port integration, place/route, bitstream or physical signoff."
close $f
exit
