# CDC physical constraints for the reviewed 125/62.5 MHz prototype clocks.
# Do NOT use asynchronous clock groups: they override max-delay checks.
set roots [get_clocks -filter {IS_GENERATED == 0}]
foreach src $roots {
 set from_clocks [get_clocks -include_generated_clocks $src]
 foreach dst $roots {
  if {$src eq $dst} {continue}
  set to_clocks [get_clocks -include_generated_clocks $dst]
  set_max_delay -datapath_only 5.0 -from $from_clocks -to $to_clocks
 }
}
# Every Gray pointer bit crosses into the FIRST synchronizer flop.
# Bound both delay and relative skew; no blanket false path masks this bound.
set gray_groups [dict create]
foreach cell [get_cells -hier -filter {NAME =~ */D0_reg}] {
 if {[regexp {^(.*)/gen_sync\[[0-9]+\]\.u_([rw]2[rw])/D0_reg$} $cell -> fifo direction]} {
  dict lappend gray_groups "$fifo/$direction" [get_pins ${cell}/D]
 }
}
if {[dict size $gray_groups] == 0} {error "No Gray-pointer CDC groups found"}
dict for {name pins} $gray_groups {
 set starts [all_fanin -flat -startpoints_only -to $pins]
 if {![llength $starts]} {error "No Gray sources for $name"}
 set_bus_skew 4.0 -from $starts -to $pins
}
puts "CDC BOUNDS: 5ns asynchronous datapath, 4ns Gray skew; [dict size $gray_groups] Gray groups"
