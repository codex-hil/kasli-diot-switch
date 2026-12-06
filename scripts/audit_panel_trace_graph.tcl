# Read-only integrated diagnostic graph inventory. No automatic CDC waiver.
set_param general.maxThreads 4
if {[llength $argv]!=3} {error "checkpoint outputdir expectedsha required"}
set expected [lindex $argv 2]
if {![regexp {^[a-f0-9]{64}$} $expected] || [lindex [exec sha256sum [lindex $argv 0]] 0] ne $expected} {error "Wrong route"}
open_checkpoint [lindex $argv 0]
set out [lindex $argv 1];file mkdir $out
set f [open $out/graph.tsv w]
puts $f "cell\tprimitive\tclock\tASYNC_REG\tpin\tstartpoints\tdriver\tdriver_primitive\tdriver_INIT\tdriver_inputs"
foreach c [lsort [get_cells -hier -filter {NAME =~ *trace_enabled.bank/* || NAME =~ *trace_on.recorder/* || NAME =~ *progress_enabled.bank/* || NAME =~ *u/progress.monitor/* || NAME =~ reset_request_reg* || NAME =~ *release_pipe_reg* || NAME =~ *mailbox/sr_reg* || NAME =~ *linktx*D*_reg* || NAME =~ xilinxmultiregimpl*reg*}]] {
 set cp [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == C}]
 if {![llength $cp]} {continue}
 foreach pin [get_pins -quiet -of_objects $c -filter {REF_PIN_NAME == D || REF_PIN_NAME == CE || REF_PIN_NAME == R || REF_PIN_NAME == S || REF_PIN_NAME == CLR || REF_PIN_NAME == PRE}] {
  set starts [lsort [all_fanin -flat -startpoints_only -to $pin]]
  set drivers [get_pins -leaf -quiet -of_objects [get_nets -segments -of_objects $pin] -filter {DIRECTION == OUT}]
  set refs {};set inits {};set inputs {}
  foreach driver $drivers {
   set dc [get_cells -of_objects $driver];lappend refs [get_property REF_NAME $dc];lappend inits [get_property INIT $dc]
   if {[string match LUT* [get_property REF_NAME $dc]]} {
    foreach inp [lsort [get_pins -of_objects $dc -filter {DIRECTION == IN}]] {
     set dp [get_pins -leaf -quiet -of_objects [get_nets -segments -of_objects $inp] -filter {DIRECTION == OUT}]
     lappend inputs "[get_property REF_PIN_NAME $inp]=[join [lsort $dp] ,]"
    }
   }
  }
  puts $f [join [list $c [get_property REF_NAME $c] [join [get_clocks -quiet -of_objects $cp] ,] [get_property ASYNC_REG $c] [get_property REF_PIN_NAME $pin] [join $starts ,] [join $drivers ,] [join $refs ,] [join $inits ,] [join $inputs {;}]] "\t"]
 }
}
close $f
puts "KD08_GRAPH_INVENTORY_COMPLETE_NOT_SIGNOFF"
