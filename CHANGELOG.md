# Changelog

All notable changes to this project are documented here.

## [Unreleased]

## [0.3.5] - The global stop is obeyed as shipped and stored keys never lose an answer

- Documentation: the server now announces the global stop as it comes (`HYDRA_UMC_SAFETY_PUBLISH_STOP=0` turns that off), while its MQTT bridge is on (off by default).
- The project manifest now says that the bridge has been tried on a bench.
- **Obeying the global stop is now the factory setting:** the bridge follows the announcement of the server without being asked; `HYDRA_UMC_CNC_GLOBAL_STOP` set to `0`, `false`, `no` or `off` switches it off. In the service file `[global_stop] enabled` is `true` when not given and in the example; a file that says `enabled = false` keeps it off. Where no stop is announced nothing is refused (unless the strict switch is on); a warning in the log says the state of the stop is unknown. With the access list of the broker on, allow the user of the bridge to subscribe to `hydra/swarm/safety/estop`. Not tried with a real machine.
- **Settings that never expired are refused:** `max_age_seconds` set to `inf` or `nan` (for the cell file or for a signal read from a file) now stops the service at load with a message; before, a reading of any age stayed valid. `debounce_ms` must be finite too.
- **The answer to a job is never lost to the key store:** when the store of used keys cannot be written, `cmd/job`, ABORT included, is still answered and the failure is logged.
- **The example configuration keeps the sender held:** `deploy/bridge-cnc.example.toml` now says `hold_sender_when = "unsafe"`, the default of the code; it said `never`, which removed that protection from whoever copied it.
- **CNCjs after a cut:** the subscription to the serial port is asked for again on every reconnection, and the new `cncjs` extra installs the socket client.
- Documentation: a `STOPPED` MTConnect execution is not idle, and the weekly run of the simulation bench no longer exists.
- **A stop that arrives late still stops:** with signed commands on, an ABORT whose signature is good is acted on even after it has expired, and each one is logged as a warning that starts with `AUDIT`; any other expired job and a bad signature are refused as before. This comes with the SDK release 0.8.0.4: every reference to HYDRA-UMC-SDK in this repository names the tag v0.8.0.4. Tested with fakes, never with a machine.
- **The signed commands switch is obeyed:** with `HYDRA_UMC_CNC_SIGNED_COMMANDS=yes` every `cmd/job` must be signed with the key in `HYDRA_UMC_CNC_COMMAND_KEY_FILE`, and without a usable key the bridge does not start. Before, the switch was accepted and unsigned jobs still ran. It stays off by default.
- Repository structure: the number of automated tests shown in the tree and in the picture is the current one (422).
## [0.3.4] - Stop, pause and resume from the server act

### Changed

- The README files in the eight languages state the current number of automated tests, 416.
- The SDK is pinned to its release 0.8.0.2: every reference to HYDRA-UMC-SDK in this repository names the tag v0.8.0.2.
- The copy of the document policy takes the canonical text of the SDK: a `package.json` that does not hold what is expected is refused with a message instead of raising.
- The lock of the shared tools records the current text of the shared files.

- READMEs: the safety note says which real machines motion commands have moved (a 3D printer and a pick and place machine, not a CNC or a laser).

### Fixed

- **The `stop`, `pause` and `resume` that the server sends now act:** `stop` and `pause` are a feed hold (`HYDRA_UMC_CNC_STOP_ACTION=soft_reset` turns `stop` into a soft reset), `resume` is the gated cycle start, and each is answered on its own result topic. Before, the bridge ignored them without an answer. Tested with fakes, never with a machine.

## [0.3.3] - Stricter configuration values and edge tests

### Fixed

- The CNC state heartbeat interval (`HYDRA_UMC_CNC_HEARTBEAT_S`) is plain ASCII digits (`30`, `2.5`). `float()` also took `1_0`, digits of other scripts and `1e1`; those now leave the heartbeat off, like any other text that is not a number.
- The configuration file now refuses an empty broker host or client id, fewer than one connection attempt, and a retry delay that is negative, not a number or infinite; before, they were accepted and failed only when the service tried to connect.

### Added

- Deterministic tests for the limits and failures of the configuration access helpers (unreadable or uninspectable directories, unreadable file, group hand-over, missing group module, read errors with no permission cause); that module now has full line and branch coverage. The uninspectable-directory test no longer recurses through the patched stat call, so it passes on Linux and under any account.

### Changed

- The lock of the shared tools records the current text of `tools/status_lights.py` and `tools/universal_readme_check.py`.
- The name and e-mail of the author are now in the file headers.

## [0.3.2] - Pinned to SDK 0.8.0.1 and shared tooling refresh

- **The SDK is pinned to its release 0.8.0.1:** every reference to HYDRA-UMC-SDK in this repository (dependency pins, workflow downloads and the lock file where there is one) names the tag v0.8.0.1.
- **The shared project tool is refreshed:** `doctor` counts a CHANGELOG note written right under the version heading, and the ecosystem release check reports a clear problem when `repositories` is not a list.
- **The README is regenerated from its source:** the iOS app is listed as SwiftUI in the related repositories, in the eight languages.

- **The shared tool lock no longer names the removed workflow:** `tools/shared_tools.lock.json` drops `dashboard-dispatch.yml`, which is not part of the repository any more.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

## [0.3.1] - Hardening and fixes

- **The SDK is pinned to its release 0.8.0.0:** every reference to HYDRA-UMC-SDK in this repository (dependency and workflows) names that tag.

- **The README says which real-time bytes of a held G-code sender still pass.**

- **A G-code sender on a shared port can no longer resume the machine while the cell is not safe:** only its lines were held, so its "resume" (`~`) and its overrides reached the controller with the door open or the cell in `SAFE_STOP`. While the gate says no, only the real-time bytes that ask, stop or lower a rate pass (`?`, `!`, Ctrl-X, safety door, jog cancel, the decreasing overrides); the rest are dropped. `hold_sender_when = "never"` lets everything through as before. Tests against the GRBL emulator.

- **A number too large for a float is refused instead of failing with an overflow:** every check of a finite number now goes through one helper, and a test keeps `math.isfinite` from being called anywhere else in the package.

- **The coverage floor of the tests follows the measured value:** it goes from 90 to 93 percent, so a drop in the coverage of the tests is caught by the CI.

## [0.3.1]

- Successful incremental build: synchronized package metadata and `hydra-umc.project.json`.

## [0.3.0] - Signed global stop release, safer soft reset and port sharing

- **A shared port holds the G-code sender by default while the cell is not safe:** with `[port_sharing]` on, `hold_sender_when` is now `unsafe` unless the configuration says `never`: the lines of the sender get `error:9` while the E-STOP is pressed, the door is open, the cell is `SAFE_STOP` or `FAULT`, or the global stop is active. Real-time bytes always pass. A deployment that does not share the port is not affected.
- **The SDK is pinned to its 0.7.6 release:** the dependency line of `pyproject.toml` and the workflows name the tag `v0.7.6` instead of a commit. With a key file for the global stop, the shared guard of that release keeps the newest signed announcement it accepted on disk across restarts.
- **The signed release of the global stop is remembered across restarts:** with `HYDRA_UMC_CNC_GLOBAL_STOP_KEY_FILE`, the bridge keeps on disk the newest signed announcement it accepted and the `READY` in force, so an old signed `READY` published again after a restart ends nothing. A file that is damaged, altered or made for another key or topic keeps the bridge still until an operator removes it and restarts; when it cannot be written a `READY` is not believed; a bridge that was stopped starts stopped. Without the variable the file is in `$STATE_DIRECTORY` (systemd), else in `$XDG_STATE_HOME/hydra-umc` or `~/.local/state/hydra-umc`; in a container keep it on a volume. `HYDRA_UMC_CNC_GLOBAL_STOP_STATE_FILE` names the file. In the configuration file of the service the same is `ready_state_file` of `[global_stop]`. The SDK pin moves to the commit that carries it.
- **Only a signed release ends the global stop, when asked:** with `HYDRA_UMC_CNC_GLOBAL_STOP_KEY_FILE` (or `ready_key_file` in `[global_stop]`) every `SAFE_STOP` is obeyed as before and a `READY` counts only when the server signed it with that key. Off without a key file. It needs the SDK version that carries the signed announcement.
- **The soft reset is a stop and the rearm has its own topic:** `cmd/soft_reset` holds the machine and resets it, but no longer clears an alarm or a door that the controller already reports (the answer says `already_stopped`). The new `cmd/reset_rearm` clears it, only with `{"confirm": "REARM"}`, a READY cell, no E-STOP, the door closed and no global stop. `[gate] reset_in_alarm` gains `separate`, the new default; `allow` and `gated` keep the earlier behaviour. Tested with doubles; not run on a machine.

## [0.2.9]

- **The status table of the README shows the exact test count as confirmed:** the table is regenerated from the recorded data, so the Tests line is green for a count that was collected and that a workflow runs. The README and its seven translations are regenerated.

- **The README names the sender hold and the gated reset:** the configuration table lists `[port_sharing] hold_sender_when` (with the `held_sender_lines` count of `cmd/status`) and `[gate] reset_in_alarm`, the test table lists the new test files, and the test counts are current. The README and its seven translations are regenerated.

- **The state counts the lines of the sender that were held:** with `hold_sender_when = "unsafe"` the answer to `cmd/status` carries `held_sender_lines`, the number of lines answered with `error:9` since the service started.

- **A soft reset that would clear an alarm can wait for a safe cell:** `reset_in_alarm` in `[gate]` is `allow` by default (nothing changes); with `gated`, when the controller reports an alarm the reset is only sent with the cell READY and no global stop, and the answer says why it was held. A reset while the machine runs or holds is still a stop and is never held back, and a status that cannot be read in time does not delay it.

- **The G-code sender can be held while the cell is not safe:** `hold_sender_when` in `[port_sharing]` is `never` by default (nothing changes); with `unsafe`, the lines of the sender get `error:9` while the E-STOP is pressed, the door is open, the cell is in SAFE_STOP or FAULT, or the global stop is active, and the real-time bytes always pass.

- **A known feed above zero now means the spindle is not stopped even when the spindle speed is not reported:** `spindle_stopped()` answered "the controller did not say" for a report that carried a feed but no spindle speed, so the spindle gate in `when_known` mode did not refuse the entry of an arm into a moving machine; a test covers it.
- **The extended real-time bytes of the sender pass at once in the shared port:** the door, jog cancel, override and spindle stop bytes of GRBL 1.1 (0x80 and above) were kept in the line buffer until the next line end and were dropped with the line when the sender gate said no, so a jog cancel did not cancel; they now go to the controller immediately, like `?`, `!`, `~` and Ctrl-X. Two tests cover it.
- **The README tells what writes the cell state file the bridge reads:** the `[cell_state] file` source is produced by HYDRA-UMC-SAFETY-ZONES when its zones file switches `cellState.enabled` on (off by default); without it a bridge on `file` reads `SAFE_STOP`. **The README states the URTC bootloader check correctly and points to its own honesty check:** the shared safety notice no longer says that the URTC bootloaders behind the relay take a shared-key HMAC-SHA256 (the main board verifies an Ed25519 record and an expansion board installs only an image the main board confirmed), and the status lines no longer send the reader to a check "above" that is further down. README and its seven translations regenerated.

- Successful incremental build: synchronized package metadata and `hydra-umc.project.json`.

## [0.2.8]

- **The configuration file lives in a directory of the service, and the account of the service is proved able to read it:** the unit runs as `hydra-umc-bridge-cnc`, which cannot enter the shared `/etc/hydra-umc` (mode 0750, group of the agent), so `bridge-cnc.toml` could not be opened there. The unit now asks systemd for `/etc/hydra-umc-bridge-cnc` (`ConfigurationDirectory=`, mode 0750) and the default of `--config` is `/etc/hydra-umc-bridge-cnc/bridge-cnc.toml`. New flags: `--prepare-config` (run as root by the first `ExecStartPre`: copies the file of the earlier place once, never overwriting, never deleting; exit 0 whether it copied, kept or found nothing; `--legacy-config` names another earlier place; it also sets the directory of the service to mode 0750 with the group of the service, whichever way systemd made it, and never touches any other directory) and `--check-access` (run as the service account by the second `ExecStartPre`, and by an installer before it stops a running service: exit 0 when the file can be read, 2 with the first directory or file the account cannot open). A permission error while loading the file now names that directory. The shared `/etc/hydra-umc` is never changed. `tests/test_config_access.py` (23 tests) covers the helpers, the two flags and the text of the unit. Not run on a CM5.

- Successful incremental build: synchronized package metadata and `hydra-umc.project.json`.

## [0.2.7]

- **Comments describe what the code does, not what it used to do:** docstrings and notes in the source and the tests say the present behaviour and the reason for it. Comments only: no behaviour changes.
- **A test fixes the strict rule of the request id:** the bridge reads the `request_id` of a command with a full match, so an id with a line break at the end (which the SDK helper accepts) is not echoed in the answer. The behaviour is unchanged; the bridge keeps its own, stricter function on purpose.
- **The SDK pin and the shared tools are up to date:** the SDK dependency names the newest release tag, and the shared tools are the canonical copies again.
- **A job whose first attempt left no answer can be looked up instead of refused, off by default:** with `HYDRA_UMC_CNC_IN_DOUBT_CONSULT=1` (or `in_doubt_consult=True`) a repeated idempotency key that was claimed but never answered (for example after a restart in the middle of a job) is answered with what the controller reports now (`in_doubt`, `machine_state`, `controller_state`, `forwarded: false`) through the `status_query` of the shared job intake. The job is never evaluated or sent again, the reading is stored so a further repeat gets the same answer, and a controller that says nothing leaves the repeat refused. Without the switch the repeat is refused exactly as before. Tested against a scripted GRBL port (`tests/test_in_doubt_and_grbl_status.py`, simulation only).

- **The state word of a GRBL report is read by the table every bridge shares:** `CncSnapshot.machine_state()` now calls `hydra_umc_sdk.grbl_status.grbl_machine_state()` and adds only `OFF` (a fault) to it, so this bridge no longer keeps its own copy. Every word the bridge read before reads the same (the numeric substate is dropped, the case is ignored, an unknown word or a value that is not text is `OFFLINE`, only `Idle` allows work); the one difference is that `Paused` now reads as holding instead of offline, and neither allows work.

- **The SDK pin moves from v0.5.9 to v0.6.4:** `pyproject.toml` and the workflows that check the SDK out (`ci.yml`, `simulation.yml`) name the same release, so the contract fixtures and the client the tests run against are the ones the SDK publishes today (job intake with its in-doubt policy, the CAN OTA progress contract, the release digest and the pin checker). `tools/bump_version.py` takes the shared copy with a single entry point. No bridge behaviour changes; the existing tests pass unchanged against the new release.
- **The unit finds the Python SDK it imports:** the unit had only its own `src` on the `PYTHONPATH`, so a service that imports `hydra_umc_sdk` started and died with `ModuleNotFoundError` when the SDK was not installed system-wide. It now also lists `/opt/hydra-umc/sdk-python`, the folder where the installer of the operating system package puts the SDK. `tests/test_unit_sdk_path.py` (4 tests) fails when the code imports the SDK and the unit does not list the folder.
- **A coverage job in CI:** the suite is run under coverage (lines and branches) on every push and the job fails below a floor that does not go down.
- **The state of the cnc cell can be published on a timer, off by default:** with `HYDRA_UMC_CNC_HEARTBEAT_S` set to a number of seconds (1 to 3600) the bridge reads its state that often and publishes it like `cmd/status`, so `observed_at` of the retained state keeps moving between commands. A reading that fails is counted and logged, and the next one is tried. Unset, empty, zero or not a number mean off. The reading takes the same lock as every other one. Tested with fake clients; no controller or broker was involved.

- **README: the platform statement:** a note says that where the README speaks of the CM5 it means the pilot bench that runs today, and that the target platform of HYDRA-UMC, an NVIDIA Jetson Orin NX 16 GB, is a design that has not been built or tested.
- **The tests have a coverage floor of 94 %:** `tools/coverage_floor.json` holds the measured line and branch coverage of the bridge, rounded down (94.3 % measured in the CI environment), and `python tools/hydra_project_tool.py coverage` warns when it falls below it (a warning, not a CI check). Tooling only: no behaviour changes.
- **The run loop of the service and the GPIO reader of the safety lines are tested:** `tests/test_service_run_and_gpio.py` (10 tests) checks the exit codes (a bridge that cannot be built or a port that cannot be reached is 3, a missing file is 2, a loop that ends or raises is 1 so the service manager restarts it), that the closers all run even when one fails, that the loop gets the broker settings of the file, and, against a fake `gpiod`, that an unsafe-high line gets a pull-up and an unsafe-low line a pull-down so a cut wire reads as unsafe, with the debounce of the file, and that a missing library stops the start with a clear message. Line coverage of `service.py` goes from 86 % to 95 % and of the bridge from 92 % to 95 %.

- **A whole job session over the topics against the GRBL emulator:** `tests/test_job_session_scenarios.py` sends the status, job, feed hold and resume topics to the real bridge while the emulated controller runs, holds, has its safety door opened and closed, latches an alarm that survives a soft reset and is unlocked, and checks that a retained command is never executed. Simulator evidence only; no real GRBL board was involved.

- Successful incremental build: synchronized package metadata and `hydra-umc.project.json`.

## [0.2.6] - A visible simulation bench: the workflow "Simulation bench" runs the emulators and fakes of the bridge without hardware on every push, by hand and once a week; docs/SIMULATION.md says what it exercises and what it cannot show. (and 1 more changes)

- **A visible simulation bench:** the workflow "Simulation bench" runs the emulators and fakes of the bridge without hardware on every push, by hand and once a week; `docs/SIMULATION.md` says what it exercises and what it cannot show.

- **The build test of the repository compiles only on CI or when allowed:** for the stacks that compile (`rust`, `go`, `android`, `flutter`, `firmware-c`), `tools/build_test.py` prints `BUILD_TEST=SKIPPED` with exit status 2 on a plain PC, never a pass; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may. The `python` and `node` stacks are not locked.

## [0.2.5] - A limit that is misspelt in the environment stops the start with a clear message, the global stop guard comes from the shared SDK and the MQTT transport has optional limits

- **A limit that is misspelt in the environment stops the start with a clear message:** without a `[hardening]` table the service reads `HYDRA_UMC_CNC_HARDENED` and the limits that go with it; a value that is not a number now ends the start (and `--check`) with `configuration error: HYDRA_UMC_CNC_...` and exit status 2, before the controller or the broker is opened, instead of a traceback in the log of a service that restarts. With the switch off the other variables are not read.

- **The guard of the global stop comes from the shared SDK:** the bridge no longer carries its own copy of `global_stop`; it imports `GlobalStopGuard`, `GlobalStopSettings` and `follow_on_connect` from `hydra_umc_sdk.global_stop`, so every bridge refuses moving commands under the same rule. The environment variables and the `[global_stop]` table are unchanged.

- **Limits of the MQTT transport, off by default:** with `HYDRA_UMC_CNC_HARDENED=1` (and the optional `HYDRA_UMC_CNC_MAX_QUEUE`, `..._MAX_PAYLOAD_BYTES`, `..._CONNECT_BACKOFF_FACTOR`, `..._CONNECT_MAX_DELAY_SECONDS` and `..._CONNECT_JITTER`) or the `[hardening]` table of the configuration file the queue of waiting commands is bounded (the oldest waiting command is dropped, the stop lane is never bounded), the size of a payload is capped (stop verbs are exempt) and the first connection retries with exponential backoff and jitter. With nothing set, nothing changes.

## [0.2.4] - Steadier broker tests

- **Steadier broker tests:** two test runs at once could be given the same port and end up sharing one broker, which made the last-will test see another run's availability message. The port of a test broker is now claimed with a file only one run can create, and a broker that lost the race for its port is detected and replaced.

## [0.2.3] - Every answer to a command published at QoS 1 and a bridge that can follow the global stop of the server

- **Every answer to a command is published at QoS 1:** the results on `cmd/<verb>/result` (feed hold, soft reset, cycle start, job, refusals and the stored answer of a repeated key) carry `qos=1` through the `qos` field of the SDK's `MqttPublish`, so a subscriber of QoS 1 or 2 gets them at least once; they used to go out at QoS 0. The retained `state` and MTConnect topics keep QoS 0. `tests/test_result_qos.py` checks every answer and runs the bridge against a real broker on a free local port.

- **The bridge can follow the global stop of the server, off by default:** with `HYDRA_UMC_CNC_GLOBAL_STOP=1` and the table `[global_stop]` of the configuration file it subscribes to the retained announcement on `hydra/swarm/safety/estop` (`HYDRA_UMC_CNC_GLOBAL_STOP_TOPIC` changes the topic) and, while the last message says `SAFE_STOP`, says anything but `READY` or cannot be read, `cmd/cycle_start_resume` and `cmd/job` (an abort passes) are refused with the reason in the answer; stops and read-only requests keep working and only `READY` ends it. `HYDRA_UMC_CNC_GLOBAL_STOP_STRICT=1` also refuses until the first announcement has been heard. Without the switch nothing changes. `tests/test_global_stop.py` covers the guard and the refusals, `tests/test_global_stop_broker.py` runs them against a real broker on a free local port (the announcement is delivered at QoS 0, 1 and 2, a retained stop is obeyed at connect, an unreadable one fails closed).

## [0.2.2] - The bridge runs as a service, a stopped machine is no longer read as idle, a shared GRBL serial port, a result that keeps its QoS and a transport tested against a real broker

- **A result keeps its QoS when a `request_id` is added to it:** the copy that carries the id used to fall back to QoS 0, which would have silently lowered any result a bridge publishes at QoS 1 or 2.

- **The MQTT transport is tested against a real broker:** `tests/test_broker_integration.py` starts a `HYDRA-UMC-MQTT-BROKER` on a free local port and runs the bridge through the shared client: the retained availability, a command answered at QoS 0, 1 and 2, a retained command that is only a replay, messages published at each QoS, the last will after an unclean loss of the link and the way back after the broker went down and up. It skips itself when node, `paho-mqtt` or the installed broker (`HYDRA_UMC_TEST_BROKER_DIR`, default the folder next to this one) are missing.

- **The bridge runs as a service.** `python -m hydra_umc_bridge_cnc --config <file>` (or the `hydra-umc-bridge-cnc` command) starts it from one TOML file: the controller (a GRBL board on a serial port, CNCjs or LinuxCNC), the sources of the E-STOP and of the door (a GPIO line with its declared unsafe level, or a small file), the sharing of the serial port with a G-code sender, the spindle gate, MTConnect, the MQTT broker and where the state of the cell comes from. A key it does not know is refused, a signal source has to declare its wiring, and everything fails closed: a signal with no source is E-STOP pressed or door open, and a signal or cell-state file that is missing, unknown or stale gives the unsafe answer. `--check` validates the file. `deploy/hydra-umc-bridge-cnc.service` is the systemd unit (`Restart=on-failure`, a closed device policy, memory limits) and `deploy/bridge-cnc.example.toml` the example file. Covered by `tests/test_service.py` against the GRBL emulator.

- **A stopped machine is no longer read as idle:** an MTConnect `STOPPED` execution (stopped until an operator resets it) used to be read as `IDLE`, so a consumer could treat the machine as free for work after a stop. It is now its own `STOPPED` machine state: no work is allowed on it, it is not resumed like a feed hold, and the MTConnect view publishes it as `STOPPED`. The state comes with the SDK release that adds it; until the pin moves the bridge reports `FAULT` for it, which refuses the same things.

- **The serial port of a GRBL board can be shared with a G-code sender:** `multiplexer.py` owns the port and serves one sender at a time over TCP (loopback only by default) while the bridge keeps its status queries and its three real-time bytes; the bridge cannot write anything else through it. It is off by default and is switched on with `HYDRA_UMC_CNC_PORT_SHARING=multiplexer`. Tested against the GRBL emulator; not run on a real board.

## [0.2.1] - Jobs through the shared intake, answers matched to their requests and a test of the real serial port

- **Jobs go through the shared intake of the SDK:** the check of a malformed job and of a repeated `idempotency_key` is the SDK's `JobIntake` instead of code of this bridge (the keys are no longer prefixed with `job:`).

- **A caller can match each answer to its request:** a command payload that is a JSON object may carry a `request_id` (a plain token of up to 64 characters: letters, digits, `.`, `_`, `:`, `-`); every result the bridge publishes for that message carries it back, also the one stored for a repeated idempotency key. The state topics are not changed. 6 tests.
- **The real serial port is tested over a pseudo-terminal:** a new test opens the port with pyserial against the GRBL emulator behind an `os.openpty()` pair and covers the status query, a real-time feed hold and the reopening of a port that went away; it runs where POSIX and pyserial are available (the CI installs pyserial) and is skipped elsewhere.

- **README in the universal layout:** the README and its seven translations follow the layout that the four families share (22 sections in a fixed order), with an architecture picture and a repository-structure picture drawn from `docs/architecture.json` and `docs/structure.json`; the CI validator checks both pictures and the file tree. Where the repository has a service or an MQTT transport, the README now says how to start it and which environment variables it reads.

- **The layout of the README is checked in the CI:** the validator runs `tools/universal_readme_check.py` and lists, as a warning, what differs from the universal layout of the README.

## [0.2.0] - Controller links and spindle gate

- **Controller links.** The bridge talks to its machine through `ControllerLink`: GRBL on a serial port (the default), a LinuxCNC installation (`linuxcnc_link.py`: reads `linuxcnc.stat`, sends only pause, abort and resume through `linuxcnc.command`, never runs a program) and a CNCjs server that owns the port (`cncjs_link.py`: reads its `controller:state` broadcast and sends only `feedhold`, `reset` and `cyclestart`, so the bridge works beside the sender that runs the programs). A resume needs a READY cell and a machine that is really holding on every link, and an old or missing reading is never an idle machine. Tested against `SimulatedLinuxcnc` and `SimulatedCncjs`; neither has touched a real LinuxCNC or CNCjs.
- **Spindle gate.** A load or an unload is refused when the controller is idle but reports a turning spindle or a moving feed. `HYDRA_UMC_CNC_SPINDLE_GATE`: `off`, `when_known` (default) or `required`. The snapshot now carries the spindle speed, the feed rate, the machine and work positions, the work offset and the overrides of the status report; a field the controller did not send is `None`, never zero.
- **MTConnect view.** `mtconnect_publish.py` turns the snapshot into MTConnect observations and serves them as SHDR over TCP (`ShdrAdapter`, read only), and, with `HYDRA_UMC_CNC_MTCONNECT=1`, publishes them retained on `hydra/bridges/cnc/mtconnect`. A controller that is not reporting is `UNAVAILABLE`, never `READY`.
- The serial port, the reconnecting connection, the status query and the real-time byte writer are the shared `hydra_umc_sdk.serial_link` instead of a copy of their own; the laser bridge reads GRBL with the same code. Needs an SDK newer than 0.3.6.
- Building no longer changes the version; raising it is the explicit `bump` command (`python tools/hydra_project_tool.py bump`). The build scripts only report the version they built, and CI fails if a build script runs a bump.
- **The MQTT transport comes from the SDK.** Connecting with retries, the publish record and the message dispatcher are the shared `hydra_umc_sdk.bridge_transport` of SDK 0.3.6 instead of a copy of their own; what is specific to this bridge (its topics and what it does with a message) stays here, and its tests are unchanged.

- **Pinned to SDK 0.3.6** (dependency and contract checkout in CI). From this version the shared bridge gate fails closed: a productive job is refused when the bridge did not pass the state it read from its machine. The bridge passes what the controller reported.
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- Added `tools/hydra_project_tool.py`: the same `validate`, `test`, `version`, `status` and `bump` commands in every repository. The checks run with `HYDRA_UMC_CI=1` and fail if the version changes; only `bump` changes it.
- The SDK is now fetched at a release tag instead of the main branch, so a change of the SDK cannot break this repository by itself.
- Successful incremental build: synchronized package metadata and `hydra-umc.project.json`.

## [0.1.9]

- Successful incremental build: synchronized package metadata and `hydra-umc.project.json`.
- The licence is written as GPL-3.0-or-later in every header and in the package metadata.

## [0.1.8] - Maturity lowered to functional

- Maturity is functional: the code, tests and documentation are in place, but nothing here has been verified on real hardware yet, so the manifest no longer claims the established level.

## [0.1.7] - The status reply that is read is the one that was asked for, and a missing cable fails closed

- **The status reply lines up with the question.** GRBL talks without being asked: the banner after every reset (opening the port resets an Arduino), `ok`/`error:N`, `[MSG:...]`, `ALARM:n`, and the late answer to an earlier `?`. The bridge used to take the next line as the answer, so once one extra line was in the buffer every query returned the previous query's reply (a machine that was running could be reported idle). It now discards what is already waiting, sends `?` and reads until a line that is a status report (`<...>`) arrives, keeping the newest one when several are waiting; no report is `OFFLINE`.
- **A missing cable no longer ends the bridge.** `ReconnectingSerialConnection` turned "no such device" into a `RuntimeError` that escaped the `OSError` handling and ended the MQTT loop at the very moment a feed hold was needed. Any failure to (re)open the port is now an `OSError` that wraps the cause, and the status query and the real-time commands fail closed on any failure. Two threads that see the same dead port reopen it once.
- **No reset when the port opens.** The port is created closed, DTR/RTS and flow control are declared off, and only then is it opened (an Arduino-based GRBL board resets on DTR).
- **A feed hold says what the controller reported.** After `!` the bridge asks for the status and `cmd/feed_hold/result` carries `controller_state_after` and `confirmed`; "a byte was written" is no longer read as "the machine stopped". One status query at a time uses the serial port.
- **A stop never waits.** Messages are handled off the network thread; `cmd/feed_hold` and `cmd/soft_reset` have a lane of their own, so a status query waiting for the controller does not delay them.
- **The loop survives anything a client sends.** Deeply nested JSON, a payload larger than 16 KiB, an unreadable payload and any unexpected failure while handling a message are answered with a refusal on the result topic instead of ending `loop_forever()`.
- **`cmd/job` answers say what they are.** The result carries `"mode": "gate-only"`; an `ABORT` says `"forwarded": false` and that nothing was stopped, and points to `cmd/feed_hold`. A failure after the idempotency key was claimed leaves an explicit answer for the key.
- **A retained state can be judged.** `state` carries `observed_at` (epoch milliseconds); `availability` is `online` once connected and the broker publishes `offline` (Last Will) when the bridge dies.
- **paho-mqtt.** The client uses the version 2 callback API, which also starts with paho-mqtt 2.0; the extra now requires `paho-mqtt>=2.1,<3`.
- `tools/inspect_controller_evidence.py` reports the canonical `OFFLINE` value on failure; the unused `subprocess` import of `tools/ci_validate.py` is gone; `LICENSE` now carries the complete GPL-3.0-or-later text.
- README (all eight languages) and `docs/` updated: the state mapping (`HOLD` is `HOLDING`), test counts and test file list, the single-serial-port model explained, no LinuxCNC claim, no HYDRA-UMC-SERVER path that does not exist, and the existing command path acknowledged in the guide.
- 25 new tests (`tests/test_hardening.py`).

## [0.1.6] - Connects to a broker that demands credentials: user, password and TLS from the environment

- The MQTT client now takes its credentials and TLS from the environment of the service (`HYDRA_MQTT_USERNAME`, `HYDRA_MQTT_PASSWORD` or `HYDRA_MQTT_PASSWORD_FILE`, `HYDRA_MQTT_TLS_CA`) through `hydra_umc_sdk.mqtt_connection`, so it can reach a production HYDRA-UMC-MQTT-BROKER, which refuses anonymous clients and evaluates its ACL for the identity of the credential.
- An explicit `username`/`password` argument still wins, and a password without a user name is refused.
- The client ID must start with the `clientIdPrefix` of the bridge's credential.
- New `tests/test_mqtt_environment.py` (a fake paho client, so it runs without paho-mqtt) proves that the environment credentials and the CA reach the client, that the explicit ones win, that nothing set is an anonymous plain connection, and that a lonely password is refused.

## [0.1.5] - A repeated idempotency key is answered once

- **Idempotency keys.** `CncMqttBridge` accepts an `IdempotencyStore` from HYDRA-UMC-SDK: the first time a job key arrives it is evaluated and its answer kept; a repeat (QoS 1 delivers some twice, a client may retry) gets the same answer and nothing is evaluated again. docs/BRIDGE_CONTRACT.md asked bridges to do this and none did.
- Three new tests (tests/test_idempotency.py).

## [0.1.4] - Reconnect by real USB device id instead of a static serial port name

- `resolve_serial_device_path()` resolves a stable USB device identifier
  (a Linux `/dev/serial/by-id/*` path, or a serial number/hwid substring
  matched against currently-enumerated ports) to whatever port name the OS
  currently has it under - a cable replug (or reboot re-enumerating USB in
  a different order) reassigning `COM3` to a different device, or moving
  this one to `COM5`, no longer breaks the connection permanently.
- `open_serial_port_by_id()` opens a real serial connection resolved this
  way.
- `ReconnectingSerialConnection` wraps any `SerialLike` factory and
  transparently reopens (via the same by-id resolution) after a real
  `OSError` from `write()`/`readline()`, retrying the failed call once on
  the healed connection - composes unchanged with `GrblSerialProbe`/
  `GrblRealtimeControl`, which already fail closed on a real OSError.
- 10 new tests. 91/91 `unittest` cases pass (`python tools/build_test.py`,
  up from 81).

## [0.1.3] - configurable MQTT authentication, and a retained command can no longer replay as a live one

- **.** `run_forever` had no way to authenticate against
  HYDRA-UMC-MQTT-BROKER's own real, opt-in `MQTT_AUTH_JSON` username/
  password CONNECT authentication - a broker deployed with credentials
  required was simply unreachable from this bridge. New optional
  `username`/`password` keyword arguments call paho-mqtt's own
  `username_pw_set()`; a `password` given without a `username` is
  rejected outright rather than silently connecting unauthenticated.
- **.** `on_connect`'s `subscribe("cmd/#")` makes the broker replay
  every currently-retained message on that wildcard immediately - on
  *every* reconnect, not just once at startup. A retained `cmd/job` (or
  any other `cmd/*` topic) would re-trigger a real physical decision with
  no new operator intent behind it. `handle_message()` now takes a
  `retained` flag and ignores any retained delivery before it reaches a
  real command; `on_message()` passes the real MQTT message's own
  `.retain` flag through.
- 7 new tests, confirmed to fail against the pre-fix code (6 real
  failures) via a local revert of just `mqtt_transport.py`, tests kept.
  81/81 `unittest` cases pass (`python tools/build_test.py`, up from 74).

## [0.1.2] - The GRBL emulator fixture now tracks real work offsets and a real planner buffer

`tests/grbl_emulator.py`: closes the two remaining real
gaps in this test double's own protocol fidelity.

- **Work coordinate offsets.** The status frame's `WCO` field used to be
  hardcoded to `0.000,0.000,0.000` no matter what a test sent - `G54`-`G59`
  selection, `G10 L2 P<n>` (set a work coordinate system's offset) and
  `G92`/`G92.1` now all actually change it, and a motion command's target
  is computed in work space and converted through whichever offset is
  active, same as real GRBL (`MPos = WPos + WCO`).
- **A real, bounded planner buffer.** Motion lines used to get an instant
  `ok` no matter how many were already in flight - now they queue against
  `planner_buffer_size` (16 blocks, matching GRBL's own
  `BLOCK_BUFFER_SIZE`), and a block accepted while the buffer is already
  full withholds its `ok` until the new `complete_next_block()` frees a
  slot: the real backpressure a G-code streamer must respect. A soft
  reset discards the whole queue rather than resuming it, and
  `complete_next_block()` refuses to advance outside `Run` (fails loudly
  instead of faking progress during Hold/Alarm/Door).

10 new tests. This bridge's own production code still never streams
G-code and never reads position (`serial_transport.py`'s own documented
boundary) - both additions are fixture-only realism, useful to any test
that wants to drive the emulator's physical side more precisely.

## [0.1.1] - A protocol-faithful GRBL v1.1 emulator, not a one-line fake

Until now the only serial test double here was `FakeSerial` - one canned
status line, no state machine, no framing. It proves this bridge's own
parsing/gating in isolation but never that the real `serial_transport.py`
code survives a controller that behaves like the real thing. New
`tests/grbl_emulator.py` is a genuine `SerialLike` GRBL v1.1 controller:
a `Grbl 1.1h ['$' for help]` welcome banner that a soft reset re-emits;
real-time bytes (`?`/`!`/`~`/Ctrl-X) processed immediately and
out-of-band, with `!`/`~` producing no `ok` exactly like real GRBL; `?`
returning a real `<State|MPos:x,y,z|FS:f,s|WCO:...>` status frame; a real
Idle -> Run <-> Hold state machine; a latched `ALARM:n` that only `$X`
or homing clears; a `Door:1` hold that blocks resume until the door
closes; and a line channel answering `ok`/`error:9`/`error:20`/`[GC:...]`
on its own frames. `trigger_alarm()`/`open_door()`/`close_door()`/
`start_program()` let a test drive the physical side. New
`tests/test_grbl_emulator.py` runs this bridge's real `GrblSerialProbe`/
`GrblRealtimeControl` end to end against it (8 tests): the RUN->HOLD->RUN
feed-hold cycle, resume refused when not actually holding, a latched
alarm surfacing as `FAULT` and surviving a soft reset, the safety door
blocking resume, and the port going dead failing closed. 65 tests total.

## [0.1.0] - A non-conforming serial write was still reported as executed

A second, closer review found the prior short-write fix only
caught a reported SHORT byte count from `GrblRealtimeControl._write()` -
`None`/a `bool`/a mismatched-but-real int (or any other non-conforming
return value) was still silently trusted as `executed=True`, just
because it wasn't a *short* int. A real pyserial connection's `write()`
always returns the real int byte count, equal to `len(command)` for a
fully-sent realtime command - both are now required exactly. For a real
feed-hold/soft-reset/resume byte this made the safety evidence itself
potentially misleading.

Fixed the real fakes in this bridge's own test suite to report a real
byte count by default (an explicit correction: fix the
fakes to comply with the production contract, don't relax production
for them), rather than keeping the old "an unreported count is trusted"
escape hatch.

## [0.0.9] - Two real regressions in interlock/serial logic

Closer review reproduced 2 real regressions in this
bridge's own real interlock/serial logic (each with a real fake-connection
probe, no hardware involved). Both fixed here, each with a new regression
test:

- **Fixed a real interlock-check-before-blocking-I/O race:** `refresh_status()` used to read the live
  `estop`/`door_closed` callables BEFORE calling `query_status()`, which
  then blocks on a real `write()`/`readline()` round trip for up to the
  connection's own timeout. A real E-STOP hit or door opened DURING that
  block went completely unnoticed by the snapshot the call returns -
  reproduced with a fake connection whose `readline()` flips both
  signals as a side effect (modelling the physical event landing while
  the real call is in flight): `cycle_start_resume` still reported
  `allowed=true`/`executed=true` and sent the real `b"~"` byte. Fixed:
  `GrblSerialProbe.query_status()` now takes the signals as callables and
  calls them itself, immediately AFTER the blocking I/O completes, never
  before it.
- **Fixed misleading safety evidence on a short serial write:** a real `0`-byte (or short) serial write raises no
  exception at all - the connection is fine, nothing actually reached
  the wire - so it used to be reported as `executed=True` purely because
  nothing crashed. For a real feed-hold/soft-reset/resume byte, this made
  the safety evidence itself misleading. Fixed: a real, reported short
  write count now produces `executed=False` with a clear reason; a
  fake/stub that does not report a byte count (returns `None`, as every
  existing test's own fake already did) is still trusted unchanged.
- 6 new regression tests (54 total), each reproducing its own
  exact scenario before the fix and passing after it.

## [0.0.8] - Real interlocks are re-read before every real command

- **Fixed a real stale-interlock-snapshot bug:**
  `cmd/cycle_start_resume` and `cmd/job` both reused
  `self._last_snapshot` - whatever door/E-STOP state was last queried,
  possibly from an unrelated `cmd/status` poll seconds or minutes
  earlier - instead of re-reading the real, current state right before
  authorizing a real command. Reproduced: door closed + no E-STOP at an
  earlier poll, then the door opens and E-STOP activates, then
  `cycle_start_resume` arrives - the stale snapshot still said HOLDING,
  so the real `b"~"` byte was sent to the serial port despite the
  CURRENT physical state being unsafe; the same gap let `cmd/job` gate a
  new job against a stale IDLE reading too. Fixed: `refresh_status()` is
  now called live, unconditionally, immediately before both decisions -
  `self._last_snapshot` itself was removed entirely (it had no other
  reader left) rather than leaving unused cached state a future edit
  could be tempted to read from again. 2 new regression tests
  (47 total, up from 45) reproduce the exact door-opens-mid-flight race
  for both commands and prove the real byte is never written / the job
  is refused.
- **Fixed a missing translation section:** the English README's own
  "observation helpers are evidence normalizers" paragraph, linking
  `docs/CONTROLLER_EVIDENCE_BOUNDARY.md`, was missing from all 6
  translations even though the file was already listed in each one's own
  Directory Structure tree. Added the equivalent paragraph + link to all
  6.

- **`tools/bump_version.py`'s own auto-generated CHANGELOG heading
  embedded a literal calendar date** (`date.today().isoformat()`) into
  this public file - every real entry here is otherwise dated only by
  its position, never a literal date. The same bug, copied from the same
  template, found and fixed in the same pass across all 5 sibling
  bridges (BRIDGE-CNC/LASER/OPENPNP/PRINTER3D/ROS2) plus HYDRA-UMC-SDK
  and HYDRA-UMC-OS. Removed before it could ever actually land one (no
  prior real build in this repo's own history shows the script running
  mechanically without a hand-written entry replacing the stub first).
  Repo-hygiene fix, no runtime code changed, no version bump.
- **`run_forever()`'s initial MQTT connect now retries with backoff**
  (`connect_with_retry()`, new) - this bridge's process used to die
  outright if it started before HYDRA-UMC-MQTT-BROKER was listening yet,
  a real race between two independent systemd units with no ordering
  guarantee across a reboot. Only `OSError` (what an unreachable broker
  actually raises) is retried; anything else surfaces immediately as a
  real bug. Once connected, paho-mqtt's own `loop_forever()` already
  handles a later mid-session drop on its own - only the first connect
  needed this.

## [0.0.7] - Real MQTT transport over the real broker

- **`mqtt_transport.py`** (new) - reaches this bridge's already-real logic
  (`GrblRealtimeControl.feed_hold`/`soft_reset`/`cycle_start_resume`,
  `CncCellBridge.plan`) over `HYDRA-UMC-MQTT-BROKER`, per the ecosystem's
  own "MQTT via the real broker, real commands included" decision -
  `hydra/bridges/cnc/cmd/{status,feed_hold,soft_reset,cycle_start_resume,
  job}` in, `hydra/bridges/cnc/state` (retained) and `.../cmd/<verb>/result`
  out. `CncMqttBridge.handle_message()` is a pure(ish) topic dispatcher over
  an already-open `SerialLike` connection - fully testable with the same
  in-memory fake `test_serial_transport.py` already uses, no real broker or
  serial port required. Adds no new physical authority: every command sent
  is one `serial_transport.py`/`cell.py` already implemented, and the same
  real-time-only boundary (never streams G-code) applies unchanged.
  `run_forever()` is the thin real-I/O glue, lazily importing the new
  optional `paho-mqtt` dependency the same way `open_serial_port()` already
  lazily imports `pyserial`. 14 new tests.

## [0.0.6] - Real GRBL serial transport (pre-real: connected, not simulated)

- **`serial_transport.py`** (new) - this bridge's first real transport:
  `GrblSerialProbe.query_status()` sends GRBL's real-time status query byte
  (`?`) over an already-open serial connection and parses the real response
  through the existing `snapshot_from_grbl_status()`. `GrblRealtimeControl`
  sends only GRBL's own real-time single-byte control characters
  (researched against
  [github.com/gnea/grbl/wiki/Grbl-v1.1-Interface](https://github.com/gnea/grbl/wiki/Grbl-v1.1-Interface#real-time-commands)):
  `feed_hold()`/`soft_reset()` are always allowed (same de-escalation
  reasoning as `ABORT`/`HOLD_POSITION` elsewhere); `cycle_start_resume()`
  uses a standalone gate requiring a genuinely `HOLDING` machine (same
  reasoning as the sibling PRINTER3D bridge's `resume_job()`). This never
  streams a G-code program - LinuxCNC/the native controller keeps all
  real-time trajectory, limits, spindle and safety authority, unchanged.
  `open_serial_port()` is the one place `pyserial` (new optional
  `[serial]` extra) is imported, lazily, degrading to a clear
  `RuntimeError` instead of a bare `ImportError` when it isn't installed.
- **Real bug found while wiring this up, fixed in `cell.py`**: a real GRBL
  controller always sends a numeric substate suffix for `Hold`/`Door`
  (`Hold:0`/`Hold:1`, `Door:0`..`Door:3`), never the bare token - the
  existing exact-match state check silently missed the suffixed form
  entirely and fell through to `OFFLINE`. Fixed by splitting off the
  substate before comparison; safe for every other token too since none of
  them use a colon.
- 15 new regression tests (serial transport, against an in-memory fake
  connection - no OS pty/socat/hardware needed; plus the real Hold/Door
  substate fix) - 28/28 tests passing (1 skipped when pyserial happens to
  be installed, proving the lazy-import failure path only when it isn't).

## [0.0.5] - Real GRBL Alarm/Jog/Home/Hold/Door states

- Added a read-only MTConnect execution normalizer for saved controller
  evidence. Known execution states map into the SDK gate; unknown values and
  missing independent safeguards remain fail-safe/offline.
- **`cell.py`** - `CncSnapshot.machine_state()` now recognizes GRBL v1.1's
  full real status-report vocabulary, researched against
  [github.com/gnea/grbl/wiki/Grbl-v1.1-Interface](https://github.com/gnea/grbl/wiki/Grbl-v1.1-Interface):
  `Jog`/`Home` (real active-motion states, previously swallowed by the
  `OFFLINE` fallback) now map to `RUNNING`; `Alarm` (GRBL's own most
  safety-critical report - limit trip, lost position, unresolved E-STOP,
  also previously indistinguishable from "not reporting") now maps to
  `FAULT`; `Door` (GRBL's own real safety-interlock state) now maps to
  `SAFE_STOP` as a defensive second signal alongside this bridge's
  existing `door_closed` input.
- `Hold` (and MTConnect's `FEED_HOLD`/`INTERRUPTED`, which already
  normalized to the same `"HOLD"` token) now correctly maps to `HOLDING`
  instead of `RUNNING` - a paused program is a real, distinct condition
  from an actively running one, matching the same real
  `print_stats.state=paused` -> `HOLDING` fix already made in the sibling
  PRINTER3D bridge. This does not change any dispatch decision
  (`evaluate_job()` only permits productive work on `IDLE` either way),
  only the accuracy of the reported state.
- 6 new/updated regression tests - 16/16 tests passing.

## [0.0.4]

- Added `docs/BRIDGE_GUIDE.md`, defining evidence scope, controller
  compatibility, script conventions and the CNC hardware acceptance gate.
- Removed the duplicated terminal BUILD & RUN section from all seven README files.
- Added an offline CLI for inspecting saved controller-evidence JSON, including
  supplied GRBL state evidence, without opening a serial, HAL or network link.
- Added CLI contract coverage; the full suite now has nine tests.
- Synchronized package metadata, ecosystem manifest and all seven README files.

## [0.0.3]

- Added read-only normalization of mapping evidence and supplied GRBL status
  lines; the module opens no serial, HAL or network connection.
- Made missing or non-Boolean E-STOP and door signals fail closed before an
  observed CNC state can be trusted.
- Added four deterministic evidence-boundary tests; the suite now has eight
  tests. Package metadata, manifest and all seven README files are synchronized.

## [0.0.2]

- Made an unexpected non-text controller state fail safe as `OFFLINE` instead
  of raising while evaluating the CNC cell boundary.
- Synchronized the English README and all six translated README files with
  the current version.
- Successful incremental build: synchronized package metadata and
  `hydra-umc.project.json`.

## [0.0.1]

- Added fail-safe CNC cell snapshot and SDK safety-gate tests.
- Added non-mutating build-test scripts and CI SDK checkout.
- Standardized README (all 7 languages) and project banner to match the
  rest of the ecosystem's established-project structure.
- Promoted to `established`: manifest, docs, build-test/CI, real local
  verification and no private-doc references all confirmed - no
  functional gap found in this bridge's own small, SDK-delegated core.
