open_checkpoint /home/codex-hil/kasli-diot-bringup/build/diot_standalone/gateware/top_route.dcp
set f [open /home/codex-hil/kasli-diot-switch/evidence/reference-clock-sites.txt w]
foreach c [get_cells -hier -filter {REF_NAME == IBUFDS_GTE2}] {
 puts $f "$c [get_property LOC $c]"
}
foreach s [get_sites -filter {SITE_TYPE == IBUFDS_GTE2}] {puts $f "$s [get_property IS_BONDED $s]"}
close $f
