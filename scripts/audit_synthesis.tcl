set root [file normalize [file join [file dirname [info script]] ..]]
set out $root/evidence/full-[lindex $argv 0]
open_checkpoint $out/synth.dcp
set_param general.maxThreads 2
report_cdc -details -file $out/synth_cdc_details.rpt
report_exceptions -ignored -file $out/ignored_exceptions.rpt
