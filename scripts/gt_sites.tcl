open_checkpoint /home/codex-hil/kasli-diot-switch/evidence/full-2/synth.dcp
set f [open /home/codex-hil/kasli-diot-switch/evidence/gt-pin-sites.txt w]
foreach pin {AN19 AN21 AN17 AN15 AL14 AN13 B23 D22 B21 B19 AG20 H18 AG16 AG14} {
 puts $f "$pin [get_sites -of_objects [get_tiles -of_objects [get_sites -of_objects [get_package_pins $pin]]]]"
}
close $f
