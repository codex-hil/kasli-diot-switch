# Qualified three-SFP candidate only. No hardware access.
set_param general.maxThreads 4
set dcp [lindex $argv 0]
set out [lindex $argv 1]
if {[file exists $out]} {error "Use a fresh output directory"}
set expected {397b709cfd944d83d1361dcbb74316ee80a83f51792c3b77ed26739de79b4662}
if {[lindex [exec sha256sum $dcp] 0] ne $expected} {error "Routed checkpoint hash mismatch"}
file mkdir $out
open_checkpoint $dcp
set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 2.5 [current_design]
set_property BITSTREAM.CONFIG.UNUSEDPIN PULLNONE [current_design]
set_property BITSTREAM.CONFIG.OVERTEMPPOWERDOWN Enable [current_design]
set_property BITSTREAM.GENERAL.COMPRESS True [current_design]
report_drc -file $out/final_drc.rpt
set bad [get_drc_violations -quiet -filter {SEVERITY == Error || SEVERITY == {Critical Warning}}]
if {[llength $bad]} {error "Blocking DRC violations: $bad"}
write_checkpoint -force $out/final.dcp
write_bitstream -force $out/panel3-switch-progress-ib4.bit
