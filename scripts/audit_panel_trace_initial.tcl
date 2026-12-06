# Read-only initial KD08 inventory. No waiver, constraint edit or bitgen.
set_param general.maxThreads 4
set expected 981aa100240ac58f9df7ddface68adf6db24f84132f5ab1746f5630c725734b3
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne $expected} {error "Wrong KD08 route checkpoint"}
open_checkpoint [lindex $argv 0]
set out [lindex $argv 1]
file mkdir $out
set f [open $out/trace_cells.tsv w]
puts $f "cell\tprimitive\tclock_net\tclocks\tASYNC_REG\treset_startpoints"
set counts [dict create]
foreach c [lsort [get_cells -hier -filter {NAME =~ *trace*}]] {
 set cp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C || REF_PIN_NAME == CLKARDCLK || REF_PIN_NAME == CLKBWRCLK}]
 if {![llength $cp]} {continue}
 set rp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == CLR || REF_PIN_NAME == PRE || REF_PIN_NAME == R || REF_PIN_NAME == S || REF_PIN_NAME == RSTRAMARSTRAM || REF_PIN_NAME == RSTRAMB || REF_PIN_NAME == RSTREGARSTREG || REF_PIN_NAME == RSTREGB}]
 set rs {};if {[llength $rp]} {set rs [lsort [all_fanin -flat -startpoints_only -to $rp]]}
 set prim [get_property REF_NAME $c]
 set clocks [join [lsort -unique [get_clocks -quiet -of_objects $cp]] ,]
 dict incr counts "$prim/$clocks"
 puts $f [join [list $c $prim [join [get_nets -quiet -of_objects $cp] ,] $clocks [get_property ASYNC_REG $c] [join $rs ,]] "\t"]
}
close $f
set f [open $out/clock_counts.txt w];dict for {k v} $counts {puts $f "$k\t$v"};close $f
report_drc -checks [get_drc_checks REQP-1839] -ruledecks default -verbose -file $out/ram_async_drc.rpt
puts "KD08_INITIAL_INVENTORY_COMPLETE"
