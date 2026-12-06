# Read-only KD06 routed netlist audit; no constraints or properties changed.
set_param general.maxThreads 4
set expected 284b2be54a99a602fe752f4ad12b3fd156692d83c4d8d3d52f4725732500eefc
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne $expected} {error "Wrong KD06 route checkpoint"}
open_checkpoint [lindex $argv 0]
set f [open [lindex $argv 1] w]
puts $f "object\tprimitive\tINIT\tASYNC_REG\tclock_net\tclocks\tD_startpoints\tPRE_startpoints"
set cells [get_cells -hier -filter {NAME =~ reset_request_reg* || NAME =~ *release_pipe_reg* || NAME =~ *tx_diagnostics.bank* || NAME =~ *mailbox/sr_reg* || NAME =~ *linktx*D0_reg* || NAME =~ xilinxmultiregimpl110_reg || NAME =~ xilinxmultiregimpl240_reg || NAME =~ xilinxmultiregimpl370_reg}]
foreach c [lsort $cells] {
 set cp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C}]
 if {![llength $cp]} {continue}
 set dp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == D}]
 set pp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == PRE}]
 set ds {};set ps {}
 if {[llength $dp]} {set ds [lsort [all_fanin -flat -startpoints_only -to $dp]]}
 if {[llength $pp]} {set ps [lsort [all_fanin -flat -startpoints_only -to $pp]]}
 puts $f [join [list $c [get_property REF_NAME $c] [get_property INIT $c] [get_property ASYNC_REG $c] [join [get_nets -of_objects $cp] ,] [join [get_clocks -of_objects $cp] ,] [join $ds ,] [join $ps ,]] "\t"]
}
close $f
