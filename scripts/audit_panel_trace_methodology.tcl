# Exact corrected KD08 full LUT async-reset fanout, including omitted report rows.
set_param general.maxThreads 4
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne "dad51d5a5f63f4b74bcfab32456405f0c9a40ceac193bcbad4162f22e0b62c8a"} {error "Wrong KD08 route"}
open_checkpoint [lindex $argv 0]
set out [lindex $argv 1];file mkdir $out
set f [open [lindex $argv 2]];set text [read $f];close $f
set matches [regexp -all -inline {LUT cell (\S+), with 2 or more inputs} $text]
set roots {};foreach {whole name} $matches {lappend roots $name}
if {[llength $roots]!=13} {error "Expected13LUTresetroots"}
set sinks [open $out/sinks.tsv w];puts $sinks "root\tsink\tprimitive\tINIT\tASYNC_REG\tclocks\tstartpoints"
set luts [open $out/luts.tsv w];puts $luts "root\tcell\tprimitive\tINIT\tinputs"
foreach name $roots {
 set c [get_cells $name];set op [get_pins -of_objects $c -filter {DIRECTION == OUT}]
 set nets [get_nets -segments -of_objects $op]
 foreach pin [lsort [get_pins -leaf -of_objects $nets -filter {DIRECTION == IN}]] {
  set cell [get_cells -of_objects $pin];set clocks [get_clocks -quiet -of_objects [get_pins -quiet -of_objects $cell -filter {REF_PIN_NAME == C}]]
  puts $sinks [join [list $name $pin [get_property REF_NAME $cell] [get_property INIT $cell] [get_property ASYNC_REG $cell] [join $clocks ,] [join [lsort [all_fanin -flat -startpoints_only -to $pin]] ,]] "\t"]
 }
 set cone [all_fanin -flat -only_cells -to $op]
 foreach lc [lsort -unique [concat $c [filter $cone {REF_NAME =~ LUT*}]]] {
  set inputs {}
  foreach ip [lsort [get_pins -of_objects $lc -filter {DIRECTION == IN}]] {
   set dp [get_pins -leaf -quiet -of_objects [get_nets -segments -of_objects $ip] -filter {DIRECTION == OUT}]
   lappend inputs "[get_property REF_PIN_NAME $ip]=[join [lsort $dp] ,]"
  }
  puts $luts [join [list $name $lc [get_property REF_NAME $lc] [get_property INIT $lc] [join $inputs {;}]] "\t"]
 }
}
close $sinks;close $luts
puts "KD08_FULL_RESET_METHODOLOGY_INVENTORY_COMPLETE"
