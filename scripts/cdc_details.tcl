set root [file normalize [file join [file dirname [info script]] ..]]
set label [lindex $argv 0]
set out $root/evidence/full-$label
set checkpoint $out/route.dcp
if {[file exists $out/optimized_route.dcp]} {set checkpoint $out/optimized_route.dcp}
open_checkpoint $checkpoint
report_cdc -details -file $out/cdc_details.rpt
