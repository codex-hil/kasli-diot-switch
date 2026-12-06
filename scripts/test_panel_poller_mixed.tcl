# Offline mixed-language simulation using Vivado's xsim.
set root [file normalize [file join [file dirname [info script]] ..]]
set out $root/evidence/panel-poller-mixed
file mkdir $out
create_project -force panel_poller_mixed $out -part xc7a200tffg1156-3
foreach f {common_functions common_primitives cfgbus_common} {
 add_files $root/reference/satcat5/src/vhdl/common/$f.vhd
}
foreach f {event_counters diagnostic_snapshot diagnostic_event_bank diagnostic_cfgbus register_interface} {
 add_files $root/rtl/$f.vhd
}
add_files $root/build/panel-counter-poller/poller.v
add_files -fileset sim_1 $root/prototypes/diagnostics/panel_poller_real_csr_tb.vhd
set_property top panel_poller_real_csr_tb [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]
set_property xsim.elaborate.mt_level off [get_filesets sim_1]
launch_simulation
close_sim
