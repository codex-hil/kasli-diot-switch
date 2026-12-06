set root [file normalize [file join [file dirname [info script]] ..]]
set out $root/evidence/sim-satcat5
file mkdir $out
create_project -force sim $out -part xc7a200tffg1156-3
add_files [glob $root/reference/satcat5/src/vhdl/common/*.vhd]
add_files [glob $root/reference/satcat5/src/vhdl/xilinx/7series_*.vhd]
add_files -fileset sim_1 [glob $root/reference/satcat5/sim/vhdl/*.vhd]
set_property top switch_core_tb [get_filesets sim_1]
set_property xsim.simulate.runtime 15ms [get_filesets sim_1]
update_compile_order -fileset sim_1
launch_simulation
close_sim
