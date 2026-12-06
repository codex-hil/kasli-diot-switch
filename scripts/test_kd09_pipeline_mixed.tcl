set root [file normalize [file join [file dirname [info script]] ..]]
set out $root/output
file mkdir $out
create_project -force kd09_pipeline_mixed $out -part xc7a200tffg1156-3
set_param general.maxThreads 4
foreach f {common_functions common_primitives cfgbus_common} {
 add_files $root/reference/satcat5/src/vhdl/common/$f.vhd
}
foreach f {event_counters cdc_snapshot diagnostic_snapshot diagnostic_event_bank diagnostic_cfgbus tx_progress_cfgbank rx_spacing_cfgbank register_interface fifo_event_trace fifo_trace_row_reader fifo_trace_session_guard fifo_trace_transport fifo_trace_cfgbank} {
 add_files $root/rtl/$f.vhd
}
add_files $root/reference/satcat5/src/vhdl/xilinx/7series_mem.vhd
add_files $root/adapters/satcat5/7series_sync.vhd
add_files $root/build/kd09-pipeline-mixed/pipeline.v
add_files -fileset sim_1 $root/prototypes/diagnostics/kd09_pipeline_real_csr_tb.vhd
set_property top kd09_pipeline_real_csr_tb [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]
set_property xsim.elaborate.mt_level off [get_filesets sim_1]
launch_simulation
close_sim
