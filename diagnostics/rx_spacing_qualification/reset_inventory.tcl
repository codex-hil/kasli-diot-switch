# Read-only exact netlist reset-domain inventory. No constraints/waivers changed.
set checkpoint [lindex $argv 0]
set expected [lindex $argv 1]
set out [lindex $argv 2]
if {[lindex [exec sha256sum $checkpoint] 0] ne $expected} {error "Qualification checkpoint hash mismatch"}
open_checkpoint $checkpoint
file mkdir $out
set f [open $out/registers.tsv w]
puts $f "cell\tprimitive\tclock\tASYNC_REG\treset_pin\treset_drivers\treset_startpoints\tce_startpoints	d_startpoints"
foreach cell [lsort [get_cells -hier -filter {IS_SEQUENTIAL == 1 && (NAME =~ *spacing_on* || NAME =~ *spacing_enabled*)}]] {
 set cp [get_pins -quiet -of_objects $cell -filter {REF_PIN_NAME == C}]
 if {![llength $cp]} {continue}
 set clocks [join [get_clocks -quiet -of_objects $cp] ,]
 set ce [get_pins -quiet -of_objects $cell -filter {REF_PIN_NAME == CE}]
 set starts {};if {[llength $ce]} {set starts [lsort [all_fanin -quiet -flat -startpoints_only -to $ce]]}
 set ds {}
 if {[regexp {/guard_sync_reg\[[01]\]$} $cell]} {
  set ds [lsort [all_fanin -quiet -flat -startpoints_only -to [get_pins ${cell}/D]]]
 }
 foreach rp [get_pins -quiet -of_objects $cell -filter {REF_PIN_NAME == CLR || REF_PIN_NAME == PRE || REF_PIN_NAME == R || REF_PIN_NAME == S}] {
  set drivers [get_pins -leaf -quiet -of_objects [get_nets -segments -of_objects $rp] -filter {DIRECTION == OUT}]
  set rs [lsort [all_fanin -quiet -flat -startpoints_only -to $rp]]
  puts $f [join [list $cell [get_property REF_NAME $cell] $clocks [get_property ASYNC_REG $cell] [get_property REF_PIN_NAME $rp] [join $drivers ,] [join $rs ,] [join $starts ,] [join $ds ,]] "\t"]
 }
}
close $f
puts "RX_SPACING_REGISTER_RESET_INVENTORY_COMPLETE"
exit
