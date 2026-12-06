set root [file normalize [file join [file dirname [info script]] ..]]
set out $root/evidence/kd03-pipeline-xsim-v1
file mkdir $out
create_project kd03_pipeline $out -part xc7a200tffg1156-3
set_param general.maxThreads 4
foreach f {common_functions common_primitives cfgbus_common} {add_files $root/reference/satcat5/src/vhdl/common/$f.vhd}
foreach f {event_counters diagnostic_snapshot diagnostic_event_bank diagnostic_cfgbus register_interface} {add_files $root/rtl/$f.vhd}
add_files $root/build/kd03-mixed/kd03_pipeline.v
add_files -fileset sim_1 $root/prototypes/diagnostics/kd03_pipeline_tb.vhd
set_property top kd03_pipeline_tb [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]
set_property xsim.elaborate.mt_level off [get_filesets sim_1]
launch_simulation
close_sim
set files [glob -nocomplain $out/kd03_pipeline.sim/sim_1/behav/xsim/mixed.PASS]
if {[llength $files] != 1 || [file size [lindex $files 0]] == 0} {error "No fresh pipeline completion verdict"}
set f [open $out/PASS w];puts $f "PASS completed actual poller/CSR/UART mixed simulation; raw bytes require host replay";close $f
close_project
