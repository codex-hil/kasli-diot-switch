set f [open /home/codex-hil/kasli-diot-switch/evidence/part-aliases.txt w]
foreach name {xc7a200tffg1156-3 xc7a200t-ffg1156-3} {
 set part [get_parts -quiet $name]
 puts $f "$name => $part"
 foreach prop {ARCHITECTURE DEVICE FAMILY PACKAGE SPEED IS_ACTIVE} {puts $f "$prop [get_property -quiet $prop $part]"}
}
close $f
