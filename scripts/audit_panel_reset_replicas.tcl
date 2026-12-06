# Offline routed-netlist inspection. No writes to checkpoint or hardware.
open_checkpoint [lindex $argv 0]
set f [open [lindex $argv 1] w]
puts $f "cell\tprimitive\tINIT\tC\tD\tCE\tR"
foreach cell [lsort [get_cells -hier -filter {NAME =~ reset_request_reg*}]] {
 if {![regexp {^reset_request_reg(_replica(_[0-9]+)?)?$} $cell]} {continue}
 set row [list $cell [get_property REF_NAME $cell] [get_property INIT $cell]]
 foreach pin {C D CE R} {
  set nets [get_nets -quiet -of_objects [get_pins -quiet $cell/$pin]]
  lappend row [join [lsort $nets] ,]
 }
 puts $f [join $row "\t"]
}
close $f
foreach cell [get_cells -hier -filter {NAME =~ reset_request_reg*}] {
 if {[regexp {^reset_request_reg(_replica(_[0-9]+)?)?$} $cell]} {report_property $cell}
}
