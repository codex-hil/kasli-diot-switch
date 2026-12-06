open_checkpoint /home/codex-hil/kasli-diot-switch/evidence/satcat5_a7-13-16/route.dcp
set f [open /home/codex-hil/kasli-diot-switch/evidence/device-clock-sites.txt w]
foreach type {MMCME2_ADV PLLE2_ADV BUFGCTRL GTPE2_CHANNEL GTPE2_COMMON} {
 set sites [get_sites -filter "SITE_TYPE == $type"]
 puts $f "$type [llength $sites] $sites"
}
close $f
