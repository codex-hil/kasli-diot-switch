# Read-only evidence for this routed candidate's four exact reset endpoints.
set_param general.maxThreads 4
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne "00973713911b483c08ddd188848f5134729f8a3d947469275cf9cafc27aed1b5"} {error "Wrong KD05 routed checkpoint"}
open_checkpoint [lindex $argv 0]
set f [open [lindex $argv 1] w]
puts $f "kind\tobject\tprimitive\tINIT\tASYNC_REG\tclock_net\tcontrol_net\tstartpoints"
foreach spec {{2 rx} {2 tx}} {
 lassign $spec p domain
 set prefix [format {switch_system/g[%d].u/%s_reset_sync/release_pipe_reg} $p $domain]
 set source ${prefix}\[8\]
 if {$domain eq "rx"} {
  set base [format {switch_system/core/gen_input[%d].u_input/u_fifo} $p]
  set tails {u_pkt_fifo/u_rst_rd u_reset_out}
 } else {
  set base [format {switch_system/core/gen_output[%d].u_output/u_fifo/u_fifo_lo} $p]
  set tails {u_pkt_fifo/u_rst_wr u_reset_in}
 }
 set names [list $source]
 foreach tail $tails {lappend names $base/$tail/release_pipe_reg\[0\]}
 foreach name $names {
  set cell [get_cells -quiet [list $name]]
  if {[llength $cell]!=1} {error "Missing exact cell $name"}
  set pre [get_pins [list $name/PRE]]
  puts $f [join [list cell $name [get_property REF_NAME $cell] [get_property INIT $cell] [get_property ASYNC_REG $cell] [join [lsort [get_nets -of_objects [get_pins [list $name/C]]]] ,] [join [lsort [get_nets -of_objects $pre]] ,] [join [lsort [all_fanin -flat -startpoints_only -to $pre]] ,]] "\t"]
 }
 for {set n 0} {$n<9} {incr n} {
  set name $prefix\[$n\];set cell [get_cells -quiet [list $name]]
  if {[llength $cell]!=1} {error "Missing chain cell $name"}
  set clock [get_nets -of_objects [get_pins [list $name/C]]]
  set control [get_nets -of_objects [get_pins [list $name/PRE]]]
  set starts [all_fanin -flat -startpoints_only -to [get_pins [list $name/D]]]
  set row [list chain $name [get_property REF_NAME $cell] [get_property INIT $cell] [get_property ASYNC_REG $cell] [join $clock ,] [join $control ,] [join $starts ,]]
  puts $f [join $row "\t"]
 }
}
close $f

set f [open [lindex $argv 2] w]
puts $f "object\tprimitive\tclock_net\tclocks"
set txcells [get_cells -hier -filter {NAME =~ *tx_diagnostics.bank*}]
if {![llength $txcells]} {error "Missing TX bank cells"}
foreach c $txcells {
 set cp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C}]
 if {[llength $cp]} {puts $f [join [list $c [get_property REF_NAME $c] [join [get_nets -of_objects $cp] ,] [join [get_clocks -of_objects $cp] ,]] "\t"]}
}
close $f
