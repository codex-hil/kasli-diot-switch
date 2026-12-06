set label [lindex $argv 0]
set out evidence/full-$label
open_checkpoint $out/route.dcp
set_param general.maxThreads 4
phys_opt_design -directive AggressiveExplore
route_design -directive Explore
report_utilization -file $out/optimized_utilization.rpt
report_timing_summary -report_unconstrained -file $out/optimized_timing.rpt
report_drc -file $out/optimized_drc.rpt
write_checkpoint -force $out/optimized_route.dcp
