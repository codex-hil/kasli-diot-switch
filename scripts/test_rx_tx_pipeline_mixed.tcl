set root [file normalize [file join [file dirname [info script]] ..]]
set out $root/output
file mkdir $out
create_project -force rx_tx_pipeline_mixed $out -part xc7a200tffg1156-3
set_param general.maxThreads 4
foreach f {common_functions common_primitives cfgbus_common} {
 add_files $root/reference/satcat5/src/vhdl/common/$f.vhd
}
foreach f {event_counters diagnostic_snapshot diagnostic_event_bank diagnostic_cfgbus register_interface} {
 add_files $root/rtl/$f.vhd
}
add_files $root/build/rx-tx-pipeline-mixed/pipeline.v
add_files -fileset sim_1 $root/prototypes/diagnostics/rx_tx_pipeline_real_csr_tb.vhd
set_property top rx_tx_pipeline_real_csr_tb [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]
set_property xsim.elaborate.mt_level off [get_filesets sim_1]
launch_simulation
close_sim
