# Exact checkpoint, read-only pin connectivity for replicated reset equivalence.
set_param general.maxThreads 4
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne "284b2be54a99a602fe752f4ad12b3fd156692d83c4d8d3d52f4725732500eefc"} {error "Wrong route"}
open_checkpoint [lindex $argv 0]
set f [open [lindex $argv 1] w]
puts $f "object\tpin\tnet\tdrivers\tIS_INVERTED"
foreach c [lsort [get_cells -hier -filter {NAME =~ reset_request_reg*}]] {
 foreach pn {D CE R C} {
  set p [get_pins $c/$pn];set n [get_nets -segments -of_objects $p]
  set drivers [lsort [get_pins -of_objects $n -filter {DIRECTION == OUT}]]
  puts $f [join [list $c $pn [join [lsort $n] ,] [join $drivers ,] [get_property IS_INVERTED $p]] "\t"]
 }
}
close $f
