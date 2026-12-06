# Offline only. Qualified pin/clock routing already in checkpoint.
set root [file normalize [file join [file dirname [info script]] ..]]
set label panel3-switch-v3
if {[llength $argv]} {set label [lindex $argv 0]}
if {![regexp {^panel3-switch-v3(-w(8|16))?$} $label]} {error "Invalid panel build label"}
set out $root/evidence/$label
open_checkpoint $out/route.dcp
# Existing audited sinara/kasli_diot.py platform, lines489-490.
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 2.5 [current_design]
set_property BITSTREAM.CONFIG.UNUSEDPIN PULLNONE [current_design]
set_property BITSTREAM.CONFIG.OVERTEMPPOWERDOWN Enable [current_design]
set_property BITSTREAM.GENERAL.COMPRESS True [current_design]
report_drc -file $out/final_drc.rpt
set bad [get_drc_violations -quiet -filter {SEVERITY == Error || SEVERITY == {Critical Warning}}]
if {[llength $bad]} {error "Blocking DRC violations: $bad"}
write_checkpoint -force $out/final.dcp
write_bitstream -force $out/panel3-switch.bit
