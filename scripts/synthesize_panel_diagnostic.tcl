# Offline synthesis only. No bitstream/programming or timing signoff.
set root [file normalize [file join [file dirname [info script]] ..]]
set out $root/evidence/panel3-diagnostic-v3
file mkdir $out
create_project -in_memory -part xc7a200tffg1156-3
set_param general.maxThreads 4
read_verilog $root/build/panel3-diagnostic-v3/panel_diagnostic.v
synth_design -top panel_diagnostic
report_utilization -file $out/synth_utilization.rpt
report_utilization -hierarchical -file $out/synth_hierarchical.rpt
write_checkpoint -force $out/synth.dcp
