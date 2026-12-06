PYTHON ?= python3
VENV_PYTHON ?= .venv/bin/python
THREADS ?= 1
LABEL ?= 11-new-learning-real
.PHONY: fetch sim-prepare sim-directed sim-scale sim-flood registers memory-model statistics tcam traffic flood-overload stalled-host pcs full-2 full-4 full-8 full-11 full-12 full-target traffic-target sim-phase optimize cdc-unit cdc-async
fetch:
	$(PYTHON) scripts/fetch_sources.py
sim-prepare:
	$(PYTHON) scripts/make_satcat5_adapters.py
	$(PYTHON) scripts/make_sim_variants.py
	$(PYTHON) scripts/make_directed_test.py
	$(PYTHON) scripts/sim_ghdl.py --compile-only switch_directed_tb
registers:
	$(PYTHON) scripts/test_register_interface.py
memory-model:
	$(PYTHON) scripts/test_memory_model.py
statistics:
	$(PYTHON) scripts/test_statistics.py
tcam:
	$(PYTHON) scripts/test_tcam_update.py
sim-directed:
	GHDL_FAST_MEMORY=1 $(PYTHON) scripts/sim_ghdl.py switch_directed_tb
sim-scale:
	$(PYTHON) scripts/run_directed_cached.py 4 8 12
sim-flood:
	GHDL_FLOOD_ONLY=1 $(PYTHON) scripts/run_directed_cached.py 2 4 8 12
traffic:
	$(PYTHON) scripts/make_traffic_test.py
	$(PYTHON) scripts/compile_traffic.py
	GHDL_TEST_TOP=switch_traffic_tb $(PYTHON) scripts/run_directed_cached.py 12
flood-overload:
	$(PYTHON) scripts/make_flood_overload_test.py
	$(PYTHON) scripts/compile_traffic.py flood_overload_tb
	GHDL_TEST_TOP=flood_overload_tb GHDL_FLOOD_ONLY=1 $(PYTHON) scripts/run_directed_cached.py 2 12
stalled-host:
	GHDL_TEST_TOP=flood_overload_tb GHDL_FLOOD_ONLY=1 GHDL_STALL_CPU=1 $(PYTHON) scripts/run_directed_cached.py 2 12
pcs:
	$(VENV_PYTHON) scripts/test_liteeth.py
full-2 full-4 full-8 full-11 full-12:
	$(VENV_PYTHON) gateware/make_shared_pma.py
	$(VENV_PYTHON) gateware/generate.py --ports $(subst full-,,$@) --shared-tx
	vivado -mode batch -source scripts/benchmark_full.tcl -tclargs $(subst full-,,$@)-learning-v1-real $(subst full-,,$@)-shared $(THREADS)
optimize:
	vivado -mode batch -source scripts/optimize_route.tcl -tclargs $(LABEL)

# Accepted deployment: 8 DIOT + 3 SFP, always with the internal CPU stream.
full-target:
	$(VENV_PYTHON) gateware/make_shared_pma.py
	$(VENV_PYTHON) gateware/generate.py --ports 11 --shared-tx --common-diot-ref
	$(PYTHON) scripts/check_generated_clock.py build/full-11-diot-shared/switch_top.v
	vivado -mode batch -source scripts/benchmark_full.tcl -tclargs 11-target-v1-real 11-diot-shared $(THREADS)

traffic-target:
	$(PYTHON) scripts/make_traffic_test.py
	$(PYTHON) scripts/compile_traffic.py
	GHDL_TEST_TOP=switch_traffic_tb GHDL_TRAFFIC_FRAMES=256 $(PYTHON) scripts/run_directed_cached.py 11

sim-phase:
	$(PYTHON) scripts/make_phase_test.py
	$(PYTHON) scripts/compile_traffic.py switch_phase_tb
	GHDL_TEST_TOP=switch_phase_tb GHDL_DATA_BYTES=4 $(PYTHON) scripts/run_directed_cached.py 2

# Run after sim-prepare; all clocks/reset tests are offline simulation only.
cdc-unit:
	$(PYTHON) scripts/check_gray_encoding.py
	$(PYTHON) scripts/test_cdc_fifo.py
	$(PYTHON) scripts/test_cdc_reset.py
	$(PYTHON) scripts/test_cdc_snapshot.py
	$(PYTHON) scripts/test_statistics_snapshot.py
	$(PYTHON) scripts/test_cdc_watchdog.py
cdc-async:
	GHDL_FAST_MEMORY=1 $(PYTHON) scripts/sim_ghdl.py --compile-only switch_directed_tb
	$(PYTHON) scripts/make_phase_test.py
	$(PYTHON) scripts/make_async_test.py
	$(PYTHON) scripts/compile_traffic.py switch_async_tb
	GHDL_TEST_TOP=switch_async_tb GHDL_DATA_BYTES=4 $(PYTHON) scripts/run_directed_cached.py 2
	GHDL_TEST_TOP=switch_async_tb $(PYTHON) scripts/run_directed_cached.py 11

# Fault injection includes expected PHY diagnostic reports; use its strict runner.
sim-rx-error:
	$(PYTHON) scripts/make_satcat5_adapters.py
	$(PYTHON) scripts/make_rx_error_test.py
	$(PYTHON) scripts/make_frame_abort_test.py
	GHDL_FAST_MEMORY=1 $(PYTHON) scripts/sim_ghdl.py --compile-only switch_directed_tb
	$(PYTHON) scripts/compile_traffic.py switch_rx_error_tb
	$(PYTHON) scripts/test_frame_abort.py
	$(PYTHON) scripts/run_rx_error_test.py
	$(PYTHON) scripts/run_rx_error_test.py --flood-only
	$(PYTHON) scripts/run_rx_error_test.py --ports 11 --width 16
.PHONY: sim-rx-error
