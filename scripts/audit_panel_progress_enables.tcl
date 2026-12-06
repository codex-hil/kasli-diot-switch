# Read-only exact KD07 held-bus enable and control synchronizer evidence.
set_param general.maxThreads 4
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne "397b709cfd944d83d1361dcbb74316ee80a83f51792c3b77ed26739de79b4662"} {error "Wrong KD07 route"}
open_checkpoint [lindex $argv 0]
set f [open [lindex $argv 1] w]
puts $f "object\tpin\tstartpoints\tdriver\tprimitive\tINIT\tinputs"
foreach c [lsort [get_cells -hier -filter {NAME =~ *progress_enabled.bank/mailbox/held_reg* || NAME =~ *progress_enabled.bank/mailbox/data_reg*}]] {
 set pin [get_pins $c/CE];set nets [get_nets -segments -of_objects $pin];set drivers [get_pins -of_objects $nets -filter {DIRECTION == OUT}]
 if {[llength $drivers]!=1} {error "Ambiguous CE driver $c"}
 set driver [lindex $drivers 0];set cell [get_cells -of_objects $driver];set inputs {}
 foreach inp [lsort [get_pins -of_objects $cell -filter {DIRECTION == IN}]] {
  set n [get_nets -segments -of_objects $inp];set d [get_pins -of_objects $n -filter {DIRECTION == OUT}]
  lappend inputs "[get_property REF_PIN_NAME $inp]=[join [lsort $d] ,]"
 }
 puts $f [join [list $c CE [join [lsort [all_fanin -flat -startpoints_only -to $pin]] ,] $driver [get_property REF_NAME $cell] [get_property INIT $cell] [join $inputs {;}]] "\t"]
}
close $f
