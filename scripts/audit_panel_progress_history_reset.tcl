# Exact KD07, read-only source monitor synchronous reset pins.
set_param general.maxThreads 4
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne "397b709cfd944d83d1361dcbb74316ee80a83f51792c3b77ed26739de79b4662"} {error "Wrong KD07 route"}
open_checkpoint [lindex $argv 0]
set f [open [lindex $argv 1] w]
puts $f "object\tprimitive\tpin\treset_startpoints\tclock\treset_driver"
foreach c [lsort [get_cells -hier -filter {NAME =~ *u/progress.monitor/*}]] {
 set cp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C}]
 if {![llength $cp]} {continue}
 set rp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == R}]
 if {[llength $rp]!=1} {error "Unexpected monitor reset pin $c"}
 set nets [get_nets -segments -of_objects $rp];set drivers [get_pins -of_objects $nets -filter {DIRECTION == OUT}]
 puts $f [join [list $c [get_property REF_NAME $c] R [join [lsort [all_fanin -flat -startpoints_only -to $rp]] ,] [join [get_clocks -of_objects $cp] ,] [join [lsort $drivers] ,]] "\t"]
}
close $f
