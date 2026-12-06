# Read-only exact KD09 route: reuse native trace-RAM control gate, then reset trees.
set_param general.maxThreads 4
source [file join [file dirname [info script]] audit_panel_trace_registered_ram.tcl]
set lf [open $out/reset_luts.tsv w];puts $lf "root\tcell\tprimitive\tINIT\tinputs"
set tf [open $out/reset_leaves.tsv w];puts $tf "root\tpin\tprimitive\tINIT\tclock"
set sf [open $out/reset_sinks.tsv w];puts $sf "root\tsink\tprimitive"
proc driver {pin} {
 set ds [get_pins -leaf -quiet -of_objects [get_nets -segments -of_objects $pin] -filter {DIRECTION == OUT}]
 if {[llength $ds]!=1} {error "Expected one driver for $pin, got $ds"}
 return [lindex $ds 0]
}
proc walk_reset {root pin} {
 global lf tf seen
 set c [get_cells -of_objects $pin];set ref [get_property REF_NAME $c]
 if {[regexp {^LUT[1-6]$} $ref]} {
  if {[info exists seen($root,$c)]} {return};set seen($root,$c) 1
  set inputs {}
  foreach ip [lsort [get_pins -of_objects $c -filter {DIRECTION == IN}]] {
   set d [driver $ip];lappend inputs "[get_property REF_PIN_NAME $ip]=$d"
   walk_reset $root $d
  }
  puts $lf [join [list $root $c $ref [get_property INIT $c] [join $inputs {;}]] "\t"]
 } else {
  set cp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C}]
  puts $tf [join [list $root $pin $ref [get_property INIT $c] [join [get_clocks -quiet -of_objects $cp] ,]] "\t"]
 }
}
foreach p {0 1 2} {
 foreach name [list "switch_system/g\[$p\].u/spacing_on.monitor/pr_reg\[0\]/PRE" "switch_system/g\[$p\].spacing_enabled.bank/mailbox/sr_reg\[0\]/PRE"] {
  set root [driver [get_pins $name]]
  walk_reset $name $root
  foreach sink [lsort [get_pins -leaf -quiet -of_objects [get_nets -segments -of_objects $root] -filter {DIRECTION == IN}]] {
   puts $sf [join [list $name $sink [get_property REF_NAME [get_cells -of_objects $sink]]] "\t"]
  }
 }
}
close $lf;close $tf;close $sf
puts "KD09_RESET_TREE_AND_TRACE_RAM_INVENTORY_COMPLETE"
exit
