# Read-only, exact three-path review. No changes to timing/netlist/checkpoint.
set_param general.maxThreads 4
open_checkpoint [lindex $argv 0]
set source {switch_system/g[2].u/rx_reset_sync/release_pipe_reg[8]}
set destinations {
 {switch_system/core/gen_input[2].u_input/u_fifo/u_pkt_fifo/u_rst_rd/release_pipe_reg[0]}
 {switch_system/core/gen_input[2].u_input/u_fifo/u_reset_out/release_pipe_reg[0]}
 {switch_system/stats/gen_stats[2].blk_stats.u_stats/u_stats/u_snapshot_rx/dst_reset/release_pipe_reg[0]}
}
set f [open [lindex $argv 1] w]
puts $f "kind\tobject\tprimitive\tINIT\tASYNC_REG\tclock_net\tcontrol_net\tstartpoints"
foreach cell_name [concat [list $source] $destinations] {
 set cell [get_cells -quiet [list $cell_name]]
 if {[llength $cell]!=1} {error "Missing exact cell: $cell_name"}
 set control [get_pins -quiet [list ${cell_name}/PRE]]
 set clock [get_nets -quiet -of_objects [get_pins [list ${cell_name}/C]]]
 set cone [all_fanin -flat -startpoints_only -to $control]
 puts $f [join [list cell $cell_name [get_property REF_NAME $cell] [get_property INIT $cell] [get_property ASYNC_REG $cell] [join [lsort $clock] ,] [join [lsort [get_nets -of_objects $control]] ,] [join [lsort $cone] ,]] "\t"]
}
set group [get_cells -hier -filter {NAME =~ switch_system/g[2].u/rx_reset_sync/*}]
# Avoid glob brackets when collecting the source's entire release chain.
foreach cell [get_cells -hier -filter {REF_NAME == FDPE}] {
 if {[string first {switch_system/g[2].u/rx_reset_sync/release_pipe_reg[} $cell]==0} {
  puts $f [join [list chain $cell [get_property REF_NAME $cell] [get_property INIT $cell] [get_property ASYNC_REG $cell] [join [get_nets -of_objects [get_pins [list ${cell}/C]]] ,] [join [get_nets -of_objects [get_pins [list ${cell}/PRE]]] ,] [join [all_fanin -flat -startpoints_only -to [get_pins [list ${cell}/D]]] ,]] "\t"]
 }
}
close $f
