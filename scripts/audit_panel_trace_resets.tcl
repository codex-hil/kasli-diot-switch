# Read-only reset/status inventory pinned to KD08 corrected route.
set_param general.maxThreads 4
set expected dad51d5a5f63f4b74bcfab32456405f0c9a40ceac193bcbad4162f22e0b62c8a
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne $expected} {error "Wrong KD08 route"}
open_checkpoint [lindex $argv 0]
set f [open [lindex $argv 1] w]
puts $f "cell\tprimitive\tINIT\tASYNC_REG\tclock\tpin\tstartpoints\tdrivers"
foreach c [lsort [get_cells -hier -filter {NAME =~ reset_request_reg* || NAME =~ *release_pipe_reg* || NAME =~ *link_tx*_reg || NAME =~ *linktx*D*_reg* || NAME =~ xilinxmultiregimpl*reg* || NAME =~ *u/progress.monitor/* || NAME =~ *tx_diagnostics.bank* || NAME =~ *mailbox/sr_reg* || NAME =~ *mailbox/dr_reg*}]] {
 set cp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C}]
 if {![llength $cp]} {continue}
 foreach pin [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == D || REF_PIN_NAME == PRE || REF_PIN_NAME == CLR || REF_PIN_NAME == R || REF_PIN_NAME == CE}] {
  set starts [lsort [all_fanin -flat -startpoints_only -to $pin]]
  set drivers [get_pins -leaf -quiet -of_objects [get_nets -segments -of_objects $pin] -filter {DIRECTION == OUT}]
  puts $f [join [list $c [get_property REF_NAME $c] [get_property INIT $c] [get_property ASYNC_REG $c] [join [get_clocks -of_objects $cp] ,] [get_property REF_PIN_NAME $pin] [join $starts ,] [join [lsort $drivers] ,]] "\t"]
 }
}
close $f
puts "KD08_RESET_INVENTORY_COMPLETE"
