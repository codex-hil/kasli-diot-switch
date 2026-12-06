# Read-only initial KD08 inventory. No waiver, constraint edit or bitgen.
set_param general.maxThreads 4
if {[llength $argv] != 3} {error "Usage: checkpoint outputdir expected_sha256"}
set expected [lindex $argv 2]
if {![regexp {^[0-9a-f]{64}$} $expected]} {error "Explicit checkpoint SHA256 required"}
if {[lindex [exec sha256sum [lindex $argv 0]] 0] ne $expected} {error "Wrong KD08 route checkpoint"}
open_checkpoint [lindex $argv 0]
set out [lindex $argv 1]
file mkdir $out
report_property [get_drc_checks REQP-1839]

report_drc -checks [get_drc_checks REQP-1839] -verbose -file $out/ram_async_drc.rpt
set vf [open $out/violations.txt w]
foreach v [get_drc_violations -quiet -filter {NAME =~ REQP-1839*}] {puts $vf $v; report_property -all $v}
close $vf
set bad 0
set ram_count 0
set f [open $out/ram_control_paths.tsv w]
puts $f "pin\tstartpoint\tprimitive\tclock\tasync_reset_net"
foreach c [lsort [get_cells -hier -filter {REF_NAME == RAMB36E1 && NAME =~ *trace*}]] {
 incr ram_count
 foreach pin [get_pins -of_objects $c -filter {DIRECTION == IN && REF_PIN_NAME != DIADI && REF_PIN_NAME != DIBDI}] {
  if {![regexp {/(WE|EN|RST|ADDR)} $pin]} {continue}
  foreach sp [all_fanin -flat -startpoints_only -to $pin] {
   set sc [get_cells -quiet -of_objects $sp]
   set clocks {};set resets {};set prim port
   if {[llength $sc]} {
    set prim [get_property REF_NAME $sc]
    set clocks [get_clocks -quiet -of_objects [get_pins -quiet -of_objects $sc -filter {REF_PIN_NAME == C}]]
    set resets [get_nets -quiet -of_objects [get_pins -quiet -of_objects $sc -filter {REF_PIN_NAME == PRE || REF_PIN_NAME == CLR}]]
   }
   if {$prim eq "FDCE" || $prim eq "FDPE"} {incr bad}
   puts $f [join [list $pin $sp $prim [join $clocks ,] [join $resets ,]] "\t"]
  }
 }
}
close $f
if {$ram_count != 4} {error "Expected4traceRAMs, got $ram_count"}
if {$bad} {error "Async-reset RAM control paths remain: $bad"}
puts "KD08_REGISTERED_RAM_ROUTE_AUDIT_PASS"
