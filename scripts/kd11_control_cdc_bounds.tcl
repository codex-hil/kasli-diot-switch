# Candidate explicit delay budget on reviewed first-stage control synchronizers.
# Not reset pins, not second stages; no false paths or hold exceptions.
set control_groups [dict create]
set constant_groups [dict create]
foreach cell [get_cells -hier -filter {REF_NAME =~ FD*}] {
 if {![regexp {/(?:req_sync_reg\[0\]|ack_sync_reg\[0\]|D0_reg)$} $cell]} {continue}
 if {[regexp {/gen_sync\[[0-9]+\]\.u_[rw]2[rw]/D0_reg$} $cell]} {continue}
 set async_property [get_property ASYNC_REG $cell]
 puts "KD11_CONTROL_ASYNC_REG $cell VALUE $async_property"
 if {![string is boolean -strict $async_property] || !$async_property} {error "First-stage candidate lacks ASYNC_REG: $cell"}
 set pins [get_pins -of_objects $cell -filter {REF_PIN_NAME == D}]
 if {[llength $pins]!=1} {error "Expected one control synchronizer D pin: $cell"}
 set starts [all_fanin -flat -startpoints_only -to $pins]
 if {![llength $starts]} {
  set drivers [get_pins -of_objects [get_nets -of_objects $pins] -filter {DIRECTION == OUT}]
  if {![llength $drivers]} {error "Undriven control synchronizer source: $cell"}
  set types [lsort -unique [get_property REF_NAME [get_cells -of_objects $drivers]]]
  foreach type $types {if {$type ni {GND VCC}} {error "Unknown static control source $type: $cell"}}
  dict set constant_groups $cell $types
  puts "KD11_CONTROL_CONSTANT_SOURCE $cell DRIVERS $types"
  continue
 }
 set clocks [get_clocks -of_objects [get_pins -of_objects [get_cells -of_objects $starts] -filter {REF_PIN_NAME == C}]]
 if {![llength $clocks]} {error "No control synchronizer source clock: $cell"}
 set period 1.0e9
 foreach clock $clocks {set p [get_property PERIOD $clock];if {$p<$period} {set period $p}}
 if {$period<=5.0} {error "Control5ns bound must be shorter than source period: $cell"}
 dict set control_groups $cell [list $starts $pins $period]
}
if {[dict size $control_groups]==0} {error "No first-stage control synchronizers"}
set constants_audit [open $out/control-cdc-constants.txt w]
puts $constants_audit "CONTROL_CONSTANT_STAGES [dict size $constant_groups]"
dict for {cell drivers} $constant_groups {puts $constants_audit "CELL $cell DRIVERS $drivers"}
close $constants_audit
# Apply every bound before timing analysis, avoiding incremental full updates.
dict for {cell group} $control_groups {
 lassign $group starts pins period
 set_max_delay -datapath_only 5.0 -from $starts -to $pins
}
update_timing
set audit [open $out/control-cdc-bounds.txt w]
puts $audit "CONTROL_FIRST_STAGES [dict size $control_groups]"
dict for {cell group} $control_groups {
 lassign $group starts pins period
 set paths [get_timing_paths -from $starts -to $pins -max_paths 1]
 if {![llength $paths]} {error "No control timing path: $cell"}
 foreach path $paths {
  set requirement [get_property REQUIREMENT $path]
  if {abs($requirement-5.0)>0.001} {error "Control physical requirement not5ns: $cell"}
 }
 puts $audit "CELL $cell MIN_SOURCE_PERIOD_NS $period MAX_DELAY_NS 5.0 ACTUAL_REQUIREMENT_NS $requirement"
}
close $audit
puts "KD11_CONTROL_FIRST_STAGES [dict size $control_groups]"
