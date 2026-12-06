# Isolated recorder synthesis, not full panel implementation or timing signoff.
set_param general.maxThreads 4
read_vhdl fifo_event_trace.vhd
synth_design -mode out_of_context -top fifo_event_trace -part xc7a200tffg1156-3
create_clock -period 8 [get_ports clk]
write_checkpoint -force recorder.dcp
report_utilization -file utilization.rpt
report_drc -checks [get_drc_checks REQP-1839] -file ram_drc.rpt
set f [open ram_controls.tsv w]
puts $f "pin\tstartpoint\tprimitive"
set bad 0
foreach ram [get_cells -hier -filter {REF_NAME =~ RAMB*}] {
 foreach p [get_pins -of_objects $ram -filter {DIRECTION == IN}] {
  if {![regexp {/(WE|EN|RST|ADDR)} $p]} {continue}
  foreach sp [all_fanin -flat -startpoints_only -to $p] {
   set c [get_cells -quiet -of_objects $sp];set ref port
   if {[llength $c]} {set ref [get_property REF_NAME $c]}
   puts $f "$p\t$sp\t$ref"
   if {$ref eq "FDCE" || $ref eq "FDPE"} {incr bad}
  }
 }
}
close $f
if {$bad} {error "Asynchronous-reset primitives drive RAM controls: $bad"}
if {![llength [get_cells -hier -filter {REF_NAME =~ RAMB*}]]} {error "No BRAM inferred"}
puts "RECORDER_SYNTHESIS_RAM_CONTROL_PASS"
