open_checkpoint /home/codex-hil/kasli-diot-switch/evidence/full-2/synth.dcp
set f [open /home/codex-hil/kasli-diot-switch/evidence/site-bonding.txt w]
foreach s [get_sites -filter {SITE_TYPE == IBUFDS_GTE2}] {
 puts $f "$s"
 foreach p [list_property $s] {if {[string match *BON* $p] || [string match *ENAB* $p] || [string match *PACK* $p]} {puts $f "$p [get_property $p $s]"}}
}
close $f
