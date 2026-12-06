# Read-only signoff diagnostics; no hardware connection or bitstream generation.
set root [file normalize [file join [file dirname [info script]] ..]]
set label [lindex $argv 0]
set out $root/evidence/full-$label
set checkpoint [file join $out route.dcp]
if {[file exists $out/optimized_route.dcp]} {set checkpoint $out/optimized_route.dcp}
open_checkpoint $checkpoint
source $root/scripts/check_sysclock.tcl
set_param general.maxThreads 2
report_cdc -details -file $out/cdc_details.rpt
report_clock_interaction -file $out/clock_interaction.rpt
report_bus_skew -file $out/bus_skew.rpt
report_exceptions -ignored -file $out/ignored_exceptions.rpt
report_methodology -file $out/methodology.rpt
exec python3 $root/scripts/check_resources.py $out/synth_utilization.rpt $out/route_utilization.rpt > $out/resource_budget.json
