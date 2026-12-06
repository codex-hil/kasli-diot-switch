# Qualified three-SFP candidate only. No hardware access.
set_param general.maxThreads 4
set dcp [lindex $argv 0]
set out [lindex $argv 1]
if {[file exists $out]} {error "Use a fresh output directory"}
set expected {44138c5e9d766368dc0c0a1f4b80da77739b77e5c57751098e854f7a15bb1e30}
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
write_bitstream -force $out/panel3-switch-reject.bit
