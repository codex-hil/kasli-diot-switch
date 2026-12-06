open_checkpoint /home/codex-hil/kasli-diot-bringup/build/diot_standalone/gateware/top_route.dcp
set f [open /home/codex-hil/kasli-diot-switch/evidence/reference-design-context.txt w]
foreach p {PART DESIGN_MODE IS_IMPLEMENTED} {puts $f "$p [get_property -quiet $p [current_design]]"}
puts $f "IO [get_property -quiet IO_BUFFER_TYPE [get_ports clk125_gtp_p]]"
close $f
