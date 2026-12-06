# Current build routing — 2026-12-04

Owner instruction supersedes the older Dell-only notes below: new heavy builds,
HDL simulations and regressions default to validated S10/Płock tools through the
HP queue. Read /home/codex-hil/docs/toolchains/s10-remote-handoff.md and HP
~/graviq-plock/{AGENTS.md,EDA.md}. Record a fallback only if the required tool is
not validated/available; do not move running jobs or remove Dell installations.
Hardware stays on its owning debug station under all canonical leases.

# Remote heavy builds

2026-10-21: new heavy builds/simulations for this project go to Dell
192.168.2.7. First read
`/home/codex-hil/docs/toolchains/heavy-builds-remote-handoff.md`
and, for Vivado, `/home/codex-hil/docs/toolchains/vivado-remote-handoff.md`.
From Optiplex use `/home/codex-hil/.local/bin/dell-build sync ghdl`,
then `dell-build run ghdl COMMAND ...`; `fetch` retrieves artifacts.
The wrapper uses the shared heavy-build lock. Do not nest another flock.
Synchronize required inputs explicitly and coordinate shared workspace use.
Normal local commands are not automatically redirected. Existing local
jobs stay running. JTAG/UART/programming and physical tests remain on
Optiplex with the existing board leases. Keep source installations/caches.
Read validation limits and exact commands in the handoff before building.
