# Read-only native statistics representative equivalence inputs, exact two DCPs.
set_param general.maxThreads 4
set output [lindex $argv 4]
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
  puts $tf [join [list $root $pin $ref [get_property -quiet INIT $c] [join [get_clocks -quiet -of_objects $cp] ,]] "\t"]
 }
}

foreach version {old new} checkpoint [list [lindex $argv 0] [lindex $argv 2]] expected [list [lindex $argv 1] [lindex $argv 3]] {
 if {[lindex [exec sha256sum $checkpoint] 0] ne $expected} {error "Wrong native alias checkpoint"}
 open_checkpoint $checkpoint
 set out $output/$version;file mkdir $out
 set lf [open $out/luts.tsv w];puts $lf "root\tcell\tprimitive\tINIT\tinputs"
 set tf [open $out/leaves.tsv w];puts $tf "root\tpin\tprimitive\tINIT\tclock"
 set ff [open $out/registers.tsv w];puts $ff "role\tcell\tprimitive\tINIT\tclock\tpin\tdriver"
 array unset seen
 foreach p {0 1 2} {
  foreach side {rx tx} {
   set prefix "switch_system/stats/gen_stats\[$p\].blk_stats.u_stats/u_stats"
   foreach kind {freq held_data received_data} {
    set found {}
    foreach bit {19 39} {
     if {$kind eq "freq"} {set name "$prefix/lat_${side}_freq_reg\[$bit\]"} else {set name "$prefix/u_snapshot_$side/${kind}_reg\[$bit\]"}
     foreach c [get_cells -quiet $name] {lappend found $c}
    }
    set found [lsort -unique $found]
    if {[llength $found]!=1} {error "Expected one $p/$side/$kind representative, got $found"}
    set c [lindex $found 0];set clock [join [get_clocks -quiet -of_objects [get_pins $c/C]] ,]
    foreach ip [get_pins -of_objects $c -filter {REF_PIN_NAME == D || REF_PIN_NAME == CE || REF_PIN_NAME == CLR || REF_PIN_NAME == PRE || REF_PIN_NAME == R || REF_PIN_NAME == S}] {
     set role "$p/$side/$kind/[get_property REF_PIN_NAME $ip]";set source [driver $ip]
     puts $ff [join [list $role $c [get_property REF_NAME $c] [get_property INIT $c] $clock [get_property REF_PIN_NAME $ip] $source] "\t"]
     walk_reset $role $source
    }
   }
  }
 }
 close $lf;close $tf;close $ff
 close_design
}
puts "KD09_NATIVE_STATS_ALIAS_INPUTS_COMPLETE"
exit
