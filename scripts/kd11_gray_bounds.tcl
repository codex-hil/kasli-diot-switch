# KD11-specific explicit physical delay bounds for every reviewed FIFO Gray bus.
# Source scripts/cdc_constraints.tcl first to construct the exact Gray groups.
# No async clock groups/false paths or hold exceptions are introduced.
if {![info exists gray_groups] || [dict size $gray_groups]==0} {error "Missing reviewed Gray groups"}
set gray_audit [open $out/gray-bounds.txt w]
puts $gray_audit "GRAY_GROUPS [dict size $gray_groups]"
dict for {name pins} $gray_groups {
 set starts [all_fanin -flat -startpoints_only -to $pins]
 if {![llength $starts] || ![llength $pins]} {error "Missing Gray endpoints: $name"}
 set clocks [get_clocks -of_objects [get_pins -of_objects [get_cells -of_objects $starts] -filter {REF_PIN_NAME == C}]]
 if {![llength $clocks]} {error "Missing Gray source clocks: $name"}
 set minimum_period 1.0e9
 foreach clock $clocks {
  set period [get_property PERIOD $clock]
  if {$period<$minimum_period} {set minimum_period $period}
 }
 if {$minimum_period<=5.0} {error "Gray5ns budget must be shorter than source period: $name"}
 set_max_delay -datapath_only 5.0 -from $starts -to $pins
 set_bus_skew 4.0 -from $starts -to $pins
 puts $gray_audit "GROUP $name SOURCE_BITS [llength $starts] ENDPOINTS [llength $pins] MIN_PERIOD_NS $minimum_period MAX_DELAY_NS 5.0 SKEW_NS 4.0"
}
close $gray_audit
puts "KD11_EXPLICIT_GRAY_GROUPS [dict size $gray_groups]"
