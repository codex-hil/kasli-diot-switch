# Exact routed KD09 candidate only. No synthesis, routing, hw_server or programming.
if {$argc != 2} {error "Usage: route.dcp output-dir"}
set route [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
file mkdir $out
set digest [lindex [exec sha256sum $route] 0]
if {$digest ne "46ae15eb6e016316ded997fddfc59e7d600159b3e10a1c9f3465cb6791a5afb2"} {error "Unexpected KD09 route digest"}
set_param general.maxThreads 4
open_checkpoint $route
if {[get_property PART [current_design]] ne "xc7a200tffg1156-3"} {error "Unexpected FPGA part"}
report_drc -ruledeck bitstream_checks -file $out/final_drc.rpt
set blockers [get_drc_violations -quiet -filter {SEVERITY == Error || SEVERITY == {Critical Warning}}]
if {[llength $blockers]} {error "Blocking final DRC: $blockers"}
write_bitstream $out/panel3-kd09-rxspacing.bit
set fd [open $out/bitstream.OK w]
puts $fd "Exact KD09 routed checkpoint, default bitstream checks passed; not programmed"
close $fd
close_design
