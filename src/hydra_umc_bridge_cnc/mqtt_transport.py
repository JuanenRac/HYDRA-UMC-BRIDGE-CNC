# =============================================================================
# HYDRA-UMC-BRIDGE-CNC - Real MQTT transport over HYDRA-UMC-MQTT-BROKER
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Reach this bridge's already-real logic over the real MQTT broker.

Every command this module can send is one `serial_transport.py` already
implements (`GrblRealtimeControl.feed_hold`/`soft_reset`/
`cycle_start_resume`) or `cell.py` already decides (`CncCellBridge.plan`
via the shared SDK's `evaluate_job`) - this module adds a new transport
(MQTT, per the ecosystem's own "MQTT via the real broker, real commands
included" decision), it does not grant any new physical authority. It
still never streams G-code: the same real-time-only boundary
`serial_transport.py` documents applies unchanged here.

`CncMqttBridge.handle_message()` is the one real place topic routing
happens, and it is a pure(ish) dispatcher over an already-open
`SerialLike` connection and 3 real signal callables (estop/door_closed/
cell_state) - fully testable with the exact same fakes
`test_serial_transport.py` already uses, no real MQTT broker or serial
port required. `run_forever()` is the thin real-I/O glue that lazily
imports `paho-mqtt` (this bridge's install docs already list it as
optional, matching `pyserial`'s own lazy-import boundary in
`serial_transport.py`) and is not itself unit-tested beyond import-time
behavior, same convention as `open_serial_port()`/`create_ros2_node()`
elsewhere in this ecosystem.

Topic scheme (published under HYDRA-UMC-MQTT-BROKER's own
`hydra/bridges/<name>/...` convention - see that repo's
`docs/BRIDGE_TOPICS.md`):
  hydra/bridges/cnc/state                    <- published, RETAINED (CncSnapshot + derived machine_state + observed_at, epoch milliseconds)
  hydra/bridges/cnc/availability             <- "online" / "offline", RETAINED (the broker publishes "offline" if this bridge dies)
  hydra/bridges/cnc/mtconnect                <- published, RETAINED, only when switched on (HYDRA_UMC_CNC_MTCONNECT=1): the same state as MTConnect observations (avail, execution, estop, door, spindle_speed, path_feedrate, system)
  hydra/bridges/cnc/cmd/status               -> (empty) refresh + publish state
  hydra/bridges/cnc/cmd/stop                 -> (empty) the common stop: a feed hold (HYDRA_UMC_CNC_STOP_ACTION=soft_reset makes it a soft reset)
  hydra/bridges/cnc/cmd/pause, cmd/resume    -> (empty) the common names of the feed hold and of the cycle start/resume
  hydra/bridges/cnc/cmd/feed_hold            -> (empty) real GRBL feed hold (the result says what the controller reported afterwards)
  hydra/bridges/cnc/cmd/soft_reset           -> (empty) real GRBL soft reset, a stop (see cmd/reset_rearm)
  hydra/bridges/cnc/cmd/reset_rearm          -> {"confirm": "REARM"} the reset that clears an alarm or a door, gated
  hydra/bridges/cnc/cmd/cycle_start_resume   -> (empty) real GRBL cycle start/resume
  hydra/bridges/cnc/cmd/job                  -> BridgeJob JSON (job_to_dict shape) - the shared bridge-contract gate (plan only: it never acts)
  hydra/bridges/cnc/cmd/<verb>/result        <- published, one JSON result per command above

feed_hold and soft_reset are handled on a lane of their own, so a status query waiting on the serial port never delays
them. A payload larger than 16 KiB, a payload that cannot be read and any unexpected failure while handling a message
are answered with a refusal on the result topic; they never end the loop.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import os
import re
import threading
import time
from dataclasses import asdict, replace
from typing import Callable

from hydra_umc_sdk.bridge_contract import CellState, JobPhase, MachineState, decision_to_dict
from hydra_umc_sdk.bridge_contract import BridgeJob
from hydra_umc_sdk.job_intake import IdempotencyStore, JobIntake
from hydra_umc_sdk.signed_commands import CommandVerifier
from hydra_umc_sdk.serial_link import RealtimeCommandResult
from hydra_umc_sdk.bridge_transport import MessageDispatcher as SharedMessageDispatcher
from hydra_umc_sdk.bridge_transport import BridgeHardening, hardening_from_environment
from hydra_umc_sdk.bridge_transport import MqttPublish, connect_with_retry, open_bridge_client  # noqa: F401  (re-exported)

from .cell import CncCellBridge, CncSnapshot, spindle_gate_from_environment
from .controller import ControllerLink, GrblController
from hydra_umc_sdk.global_stop import GlobalStopGuard, GlobalStopSettings, follow_on_connect, settings_from_environment
from .heartbeat import StateHeartbeat, interval_from_environment
from .mtconnect_publish import DEFAULT_DEVICE, observations_payload
from .serial_transport import SerialLike

TOPIC_PREFIX = "hydra/bridges/cnc/"
AVAILABILITY_TOPIC = f"{TOPIC_PREFIX}availability"
MTCONNECT_TOPIC = f"{TOPIC_PREFIX}mtconnect"
MTCONNECT_ENVIRONMENT = "HYDRA_UMC_CNC_MTCONNECT"
IN_DOUBT_CONSULT_ENVIRONMENT = "HYDRA_UMC_CNC_IN_DOUBT_CONSULT"

# A command is a few hundred bytes; anything larger is not a command, and parsing it is how a hostile payload costs the bridge its memory or its stack.
MAX_PAYLOAD_BYTES = 16 * 1024

# Handled on their own lane: a stop must never wait behind a status query.
STOP_VERBS = frozenset({"cmd/feed_hold", "cmd/soft_reset", "cmd/stop", "cmd/pause"})

# The names every bridge answers to (the server sends them), and what each one does here. `stop` can be changed with the variable below.
STOP_ACTION_ENVIRONMENT = "HYDRA_UMC_CNC_STOP_ACTION"
COMMON_VERBS = {"cmd/stop": "cmd/feed_hold", "cmd/pause": "cmd/feed_hold", "cmd/resume": "cmd/cycle_start_resume"}

# What a payload of `cmd/reset_rearm` has to say: a reset that clears a latched state is never sent by an empty or a stray message.
REARM_CONFIRMATION = "REARM"
RESET_IN_ALARM_MODES = ("separate", "allow", "gated")
# The states of the controller that a reset would clear (GRBL: Alarm and Door; OFF of LinuxCNC).
_LATCHED_STATES = (MachineState.FAULT, MachineState.SAFE_STOP)

# Refused while the server announces a global stop (when the bridge follows it): a resume moves the machine, a job asks for work (an abort is let through).
MOVING_VERBS = frozenset({"cmd/cycle_start_resume", "cmd/resume", "cmd/reset_rearm"})
GLOBAL_STOP_ENVIRONMENT_NAME = "CNC"

# Obeying the global stop is the factory setting: a host switches it off with one of these words in HYDRA_UMC_CNC_GLOBAL_STOP.
GLOBAL_STOP_OFF_WORDS = frozenset({"0", "false", "no", "off"})


def global_stop_settings_from_environment() -> GlobalStopSettings:
    """The `HYDRA_UMC_CNC_GLOBAL_STOP*` switches of the host, with the stop obeyed unless the first one says 0, false, no or off."""
    value = os.environ.get(f"HYDRA_UMC_{GLOBAL_STOP_ENVIRONMENT_NAME}_GLOBAL_STOP", "").strip().lower()
    return dataclasses.replace(settings_from_environment(GLOBAL_STOP_ENVIRONMENT_NAME), enabled=value not in GLOBAL_STOP_OFF_WORDS)

_LOG = logging.getLogger(__name__)


def _snapshot_payload(snapshot: CncSnapshot, observed_at_ms: int, held_lines: int | None = None) -> str:
    payload = asdict(snapshot)
    if held_lines is not None:
        payload["held_sender_lines"] = held_lines
    payload["machine_state"] = snapshot.machine_state().value
    # when this reading was taken: a retained state without it cannot be told from one that is hours old
    payload["observed_at"] = observed_at_ms
    return json.dumps(payload)


_REQUEST_ID = re.compile(r"[A-Za-z0-9._:-]{1,64}")


def request_id_of(payload: bytes) -> str | None:
    """The `request_id` a caller put in a JSON-object payload, when it is a short plain token; None otherwise (no payload, not JSON, not an object, no id, or an id that is not a plain token)."""
    if not payload or not payload.lstrip().startswith(b"{"):
        return None
    try:
        value = json.loads(payload).get("request_id")
    except (ValueError, AttributeError):
        return None
    return value if isinstance(value, str) and _REQUEST_ID.fullmatch(value) else None


RESULT_QOS = 1  # an answer to a command is published at least once, like the events of the other bridges


def with_request_id(publishes: list[MqttPublish], request_id: str | None) -> list[MqttPublish]:
    """Adds `request_id` to every result the bridge publishes for a command, so that a caller with several commands in flight can tell which answer is which. The state topics are left alone."""
    if request_id is None:
        return publishes
    out: list[MqttPublish] = []
    for publish in publishes:
        if publish.topic.endswith("/result"):
            try:
                body = json.loads(publish.payload)
            except ValueError:
                body = None
            if isinstance(body, dict):
                body["request_id"] = request_id
                publish = MqttPublish(publish.topic, json.dumps(body), publish.retain, publish.qos)
        out.append(publish)
    return out


def _refusal(suffix: str, reason: str) -> list[MqttPublish]:
    """The answer to a command that could not be handled; nothing for a topic that is not a `cmd/<verb>`."""
    parts = suffix.split("/")
    if len(parts) != 2 or parts[0] != "cmd":
        return []
    return [MqttPublish(f"{TOPIC_PREFIX}{suffix}/result", json.dumps({"allowed": False, "executed": False, "reason": reason}), qos=RESULT_QOS)]


class CncMqttBridge:
    """Real command/telemetry dispatch for this bridge's MQTT topics.

    `estop`/`door_closed`/`cell_state` are callables, not fixed values -
    the real signals they read (an E-STOP line, a door sensor, the cell's
    own coordination state) can change between messages, and this bridge
    must always act on the current reading, never a stale one captured at
    construction time.
    """

    def __init__(
        self,
        connection: SerialLike | None,
        estop: Callable[[], bool],
        door_closed: Callable[[], bool],
        cell_state: Callable[[], CellState],
        idempotency: IdempotencyStore | None = None,
        *,
        clock: Callable[[], float] = time.time,
        controller: ControllerLink | None = None,
        spindle_gate: str | None = None,
        mtconnect: bool | None = None,
        mtconnect_device: str = DEFAULT_DEVICE,
        global_stop: GlobalStopGuard | GlobalStopSettings | None = None,
        in_doubt_consult: bool | None = None,
        reset_in_alarm: str = "separate",
    ) -> None:
        """``connection`` is the GRBL serial port; pass ``controller`` instead (a ``LinuxcncController``, a ``CncjsController``)
        for a machine that is not a GRBL board on a port of its own. ``spindle_gate`` is the mode of the spindle gate for the
        phases in which an arm reaches into the machine (see ``CncCellBridge``); when it is not given, it is read from
        ``HYDRA_UMC_CNC_SPINDLE_GATE`` (default ``when_known``). ``mtconnect`` switches on the retained MTConnect observations
        topic; when it is not given, it follows ``HYDRA_UMC_CNC_MTCONNECT=1`` (default off). ``global_stop`` makes the bridge follow the global stop announced by the server (see
        ``global_stop.py``); when it is not given it is followed unless ``HYDRA_UMC_CNC_GLOBAL_STOP`` says 0, false, no or off. ``in_doubt_consult`` makes a repeated job key whose first attempt left no
        answer be answered with what the controller reports now instead of a plain refusal; when it is not given it follows
        ``HYDRA_UMC_CNC_IN_DOUBT_CONSULT=1`` (default off). The job is never evaluated or sent again either way."""

        if controller is None:
            if connection is None:
                raise ValueError("a serial connection or a controller link is required")
            controller = GrblController(connection)
        # docs/BRIDGE_CONTRACT.md: the idempotency key of a job is handled once; a repeat gets the answer that was given, nothing is evaluated again
        self._idempotency = idempotency
        # what arrives as a job goes through the shared intake: a malformed one is refused and a repeated key is answered from the store
        consult = in_doubt_consult if in_doubt_consult is not None else os.environ.get(IN_DOUBT_CONSULT_ENVIRONMENT, "").strip() == "1"
        self._intake = JobIntake(idempotency, CommandVerifier.from_environment("CNC"), in_doubt_policy="consult" if consult else "refuse", status_query=self._report_for_job_in_doubt)
        self._connection = connection
        self._estop = estop
        self._door_closed = door_closed
        self._cell_state = cell_state
        if reset_in_alarm not in RESET_IN_ALARM_MODES:
            raise ValueError(f"reset_in_alarm must be one of {', '.join(RESET_IN_ALARM_MODES)}, got {reset_in_alarm!r}")
        self._reset_in_alarm = reset_in_alarm
        self.held_lines_reader: Callable[[], int] | None = None  # set by the service when the sender is held: shown in the state
        self._clock = clock
        # one status query at a time on the serial port: two readers would take each other's replies
        self._status_lock = threading.Lock()
        self._controller = controller
        self._gate = CncCellBridge(spindle_gate if spindle_gate is not None else spindle_gate_from_environment())
        self._mtconnect = mtconnect if mtconnect is not None else os.environ.get(MTCONNECT_ENVIRONMENT, "").strip() == "1"
        self._mtconnect_device = mtconnect_device
        if isinstance(global_stop, GlobalStopGuard):
            self.global_stop = global_stop
        elif global_stop is not None:
            self.global_stop = GlobalStopGuard(global_stop)
        else:
            self.global_stop = GlobalStopGuard(global_stop_settings_from_environment())

    def refresh_status(self) -> CncSnapshot:
        """Query real GRBL status now.

        Deliberately no caching at all: a result kept for
        `cycle_start_resume`/`cmd/job` to reuse instead of querying again
        would let a real door/E-STOP change between two messages go
        unnoticed until the next unrelated status poll happened to catch
        it. Every command that can move the machine or start a job calls
        this fresh, immediately before deciding, every time - there is no
        snapshot field at all, so no unused dead state a future edit could
        be tempted to read from.

        The
        `self._estop`/`self._door_closed` callables are passed straight
        through to `query_status()` rather than called here - GRBL's own
        status query blocks on `readline()` for up to the connection's
        real timeout, and calling these here (before that block) would
        capture a pre-block reading a real E-STOP hit or door open DURING
        the wait could invalidate before this method even returns.
        `query_status()` itself calls them right after the blocking I/O
        completes, immediately before deciding.
        """

        with self._status_lock:
            return self._controller.read_snapshot(estop=self._estop, door_closed=self._door_closed)

    def _report_for_job_in_doubt(self, job: BridgeJob) -> str | None:
        """What the controller says now about a job whose first attempt left no answer (the `status_query` of the shared intake).

        It is a reading, not a decision: the job is not evaluated and nothing is sent. A controller that cannot be read gives no answer and the repeat is refused.
        """
        snapshot = self.refresh_status()
        if not snapshot.controller_state:
            return None  # the controller said nothing: there is nothing to report, the repeat stays refused
        report = {
            "allowed": False,
            "mode": "gate-only",
            "forwarded": False,
            "in_doubt": True,
            "reason": f"the first attempt of this job left no answer; the controller now reports {snapshot.machine_state().value} and the job is not evaluated again",
            "machine_state": snapshot.machine_state().value,
            "controller_state": snapshot.controller_state,
        }
        return json.dumps(report)

    def handle_message(self, topic: str, payload: bytes, *, retained: bool = False) -> list[MqttPublish]:
        """Route one inbound message and put the `request_id` the caller sent (a plain token in a JSON payload) into each result, so answers can be matched to requests."""

        if retained or len(payload) > MAX_PAYLOAD_BYTES:
            return self._route(topic, payload, retained=retained)
        return with_request_id(self._route(topic, payload, retained=retained), request_id_of(payload))

    def _route(self, topic: str, payload: bytes, *, retained: bool = False) -> list[MqttPublish]:
        """Route one real inbound MQTT message to the real command it names.

        An unrecognised topic (this bridge subscribes to `cmd/#`, a
        wildcard) is silently ignored rather than erroring - a future
        sibling topic under `cmd/` this version does not know about yet
        must never crash the whole message loop.

        `retained` is True when the broker delivered this message
        because of the MQTT retain flag (a `mosquitto_pub -r`-style
        mistake, or any publisher that set it), not because a client just
        published it live. `on_connect()`'s own `subscribe("cmd/#")`
        replays every currently-retained message on that wildcard the
        instant it (re)subscribes - which happens on every reconnect, not
        just once at startup - so a retained `cmd/job` or (on the printer
        bridge) `cmd/start`/`cmd/resume` would otherwise re-trigger a real
        physical action every single time this bridge reconnects, with no
        new operator intent behind it at all. A retained delivery is
        always ignored here, before it ever reaches a real command.

        This never raises: an oversized payload and any failure while handling
        the message come back as a refusal on the verb's result topic.
        """

        if retained:
            return []
        if not topic.startswith(TOPIC_PREFIX):
            return []
        suffix = topic[len(TOPIC_PREFIX) :]
        if len(payload) > MAX_PAYLOAD_BYTES:
            return _refusal(suffix, f"payload is larger than {MAX_PAYLOAD_BYTES} bytes")
        refused = self.global_stop.refusal(suffix, payload, moving=MOVING_VERBS)
        if refused is not None:
            return _refusal(suffix, refused)
        try:
            return self._dispatch(suffix, payload)
        except Exception as error:  # noqa: BLE001 - nothing a message does may end the loop
            _LOG.exception("could not handle %s", topic)
            return _refusal(suffix, f"the command could not be handled: {type(error).__name__}")

    def _common_verb(self, suffix: str, payload: bytes) -> list[MqttPublish]:
        """Runs the command behind a common name and answers on the topic of the name that was asked."""
        action = COMMON_VERBS[suffix]
        if suffix == "cmd/stop" and os.environ.get(STOP_ACTION_ENVIRONMENT, "").strip() == "soft_reset":
            action = "cmd/soft_reset"
        return [
            MqttPublish(f"{TOPIC_PREFIX}{suffix}/result", publish.payload, publish.retain, publish.qos) if publish.topic == f"{TOPIC_PREFIX}{action}/result" else publish
            for publish in self._dispatch(action, payload)
        ]

    def _dispatch(self, suffix: str, payload: bytes) -> list[MqttPublish]:
        if suffix in COMMON_VERBS:
            return self._common_verb(suffix, payload)
        if suffix == "cmd/status":
            snapshot = self.refresh_status()
            now_ms = int(self._clock() * 1000)
            publishes = [MqttPublish(f"{TOPIC_PREFIX}state", _snapshot_payload(snapshot, now_ms, self.held_lines_reader() if self.held_lines_reader is not None else None), retain=True)]
            if self._mtconnect:
                publishes.append(MqttPublish(MTCONNECT_TOPIC, json.dumps(observations_payload(snapshot, now_ms, self._mtconnect_device)), retain=True))
            return publishes
        if suffix == "cmd/feed_hold":
            result = self._controller.feed_hold()
            answer = asdict(result)
            if result.executed:
                # GRBL does not answer "!": ask it what it is doing now, so that "sent" is not read as "stopped"
                self._confirm(answer)
            return [MqttPublish(f"{TOPIC_PREFIX}cmd/feed_hold/result", json.dumps(answer), qos=RESULT_QOS)]
        if suffix == "cmd/reset_rearm":
            return [MqttPublish(f"{TOPIC_PREFIX}cmd/reset_rearm/result", json.dumps(self._reset_rearm(payload)), qos=RESULT_QOS)]
        if suffix == "cmd/soft_reset":
            if self._reset_in_alarm == "separate":
                return [MqttPublish(f"{TOPIC_PREFIX}cmd/soft_reset/result", json.dumps(self._stop_reset()), qos=RESULT_QOS)]
            refusal = self._reset_refusal()
            if refusal is not None:
                result = RealtimeCommandResult(False, False, refusal)
                return [MqttPublish(f"{TOPIC_PREFIX}cmd/soft_reset/result", json.dumps(asdict(result)), qos=RESULT_QOS)]
            result = self._controller.soft_reset()
            return [MqttPublish(f"{TOPIC_PREFIX}cmd/soft_reset/result", json.dumps(asdict(result)), qos=RESULT_QOS)]
        if suffix == "cmd/cycle_start_resume":
            # The real, current door/E-STOP state is re-read right before
            # authorizing a real motion command, never taken from whatever
            # was last queried (possibly a `cmd/status` poll seconds or
            # minutes earlier). Otherwise: door closed + no E-STOP at the
            # last poll, then the door opens and E-STOP activates, then
            # `cycle_start_resume` arrives - a stale snapshot would still
            # say HOLDING (not FAULT), so the real b"~" byte would be sent
            # despite the CURRENT physical state being unsafe. So:
            # refresh_status() live, immediately before deciding - never
            # a cached read for a command that actually moves the machine.
            snapshot = self.refresh_status()
            result = self._controller.cycle_start_resume(self._cell_state(), snapshot)
            return [MqttPublish(f"{TOPIC_PREFIX}cmd/cycle_start_resume/result", json.dumps(asdict(result)), qos=RESULT_QOS)]
        if suffix == "cmd/job":
            return [self._handle_job(payload)]
        return []

    def _reset_refusal(self) -> str | None:
        """Why a soft reset is not sent now, or None to send it. Only with ``reset_in_alarm = "gated"``: a reset that clears an alarm needs the cell READY and no global stop.

        A reset while the machine runs or holds is a stop and is never held back; when the state cannot be read in time the reset is sent (still a stop)."""

        if self._reset_in_alarm != "gated":
            return None
        try:
            state = self.refresh_status().machine_state()
        except Exception:  # noqa: BLE001 - not being able to read must never delay a stop
            return None
        if state not in (MachineState.FAULT, MachineState.SAFE_STOP):
            return None
        if self.global_stop.enabled and self.global_stop.blocks():
            return "the reset of an alarm is held while the global stop is active"
        if self._cell_state() is not CellState.READY:
            return f"the reset of an alarm is held while the cell is {self._cell_state().value}"
        return None

    def _stop_reset(self) -> dict:
        """The soft reset as a stop and nothing else (``reset_in_alarm = "separate"``): it never clears a latched state.

        The machine is held first, so that nothing here delays the stop, and then asked what it reports. In alarm or door (or off) it is already
        stopped and a reset would arm it again: nothing more is sent and ``cmd/reset_rearm`` is the way. A state that cannot be read, or a
        status query that is already using the port, is a reason to send the reset, never to hold it back."""

        try:
            self._controller.feed_hold()
        except Exception:  # noqa: BLE001 - a hold that cannot be sent must not keep the reset from being tried
            _LOG.warning("the feed hold before a soft reset could not be sent", exc_info=True)
        latched = self._latched_state()
        if latched is not None:
            answer = asdict(RealtimeCommandResult(True, False, f"the machine is already stopped ({latched.value}); a reset would clear it: publish cmd/reset_rearm"))
            answer["already_stopped"] = True
            return answer
        return asdict(self._controller.soft_reset())

    def _latched_state(self) -> MachineState | None:
        """FAULT or SAFE_STOP when the controller itself reports one now; None when it does not, or when it cannot be asked without waiting.

        The word of the controller decides, not the safeguards of the cell: with the E-STOP pressed and a controller that still reports a move, the reset is a stop."""

        if not self._status_lock.acquire(blocking=False):
            return None
        try:
            snapshot = self._controller.read_snapshot(estop=self._estop, door_closed=self._door_closed)
            state = replace(snapshot, estop=False, door_closed=True).machine_state()
        except Exception:  # noqa: BLE001 - not being able to read must never delay a stop
            return None
        finally:
            self._status_lock.release()
        return state if state in _LATCHED_STATES else None

    def _reset_rearm(self, payload: bytes) -> dict:
        """The reset that clears an alarm or a door: only with the confirmation word, a READY cell, no E-STOP, the door closed and a controller that reports a latched state.

        The global stop refuses this verb before it gets here (``MOVING_VERBS``)."""

        def refused(reason: str) -> dict:
            return asdict(RealtimeCommandResult(False, False, reason))

        try:
            confirmed = json.loads(payload).get("confirm") == REARM_CONFIRMATION
        except (ValueError, AttributeError):
            confirmed = False
        if not confirmed:
            return refused(f'a rearm needs the confirmation {{"confirm": "{REARM_CONFIRMATION}"}}')
        cell = self._cell_state()
        if cell is not CellState.READY:
            return refused(f"cell is {cell.value}, not READY")
        snapshot = self.refresh_status()
        if snapshot.estop or not snapshot.door_closed:
            return refused("the E-STOP is pressed or the door is open")
        state = replace(snapshot, estop=False, door_closed=True).machine_state()
        if state not in _LATCHED_STATES:
            return refused(f"CNC is {state.value}: there is nothing to rearm (cmd/soft_reset stops)")
        return asdict(self._controller.soft_reset())

    def _confirm(self, answer: dict) -> None:
        """Add what the controller reported after a feed hold to `answer`."""
        try:
            after = self.refresh_status()
        except Exception:  # noqa: BLE001 - the hold was sent; failing to confirm it must not hide that
            answer["confirmed"] = False
            answer["controller_state_after"] = ""
            return
        answer["controller_state_after"] = after.controller_state
        answer["confirmed"] = after.machine_state() is MachineState.HOLDING

    def _handle_job(self, payload: bytes) -> MqttPublish:
        result_topic = f"{TOPIC_PREFIX}cmd/job/result"
        # A malformed job payload (bad JSON, missing field, unknown enum
        # value) must fail closed with a real, honest "not allowed"
        # decision on the same result topic a caller is already listening
        # to - never a raised exception that would kill the whole message
        # loop and silently stop this bridge from answering anything else.
        try:
            raw = json.loads(payload)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            decision = {"allowed": False, "reason": f"malformed job payload: {error}"}
            return MqttPublish(result_topic, json.dumps(decision), qos=RESULT_QOS)
        intake = self._intake.accept(raw if isinstance(raw, dict) else {}, topic=f"{TOPIC_PREFIX}cmd/job")
        if intake.unsigned:
            return MqttPublish(result_topic, json.dumps({"allowed": False, "reason": intake.reason}), qos=RESULT_QOS)
        if intake.job is None:
            reason = intake.reason.removeprefix("malformed job: ")
            return MqttPublish(result_topic, json.dumps({"allowed": False, "reason": f"malformed job payload: {reason}"}), qos=RESULT_QOS)
        job = intake.job
        key = job.idempotency_key
        if intake.duplicate:
            stored = self._intake.recall(key)
            if stored is None and intake.in_doubt:
                stored = self._intake.resolve_in_doubt(job)
            fallback = {"allowed": False, "reason": "this idempotency_key was already handled"}
            return MqttPublish(result_topic, stored if stored is not None else json.dumps(fallback), qos=RESULT_QOS)
        try:
            # -
            # same real gap as cycle_start_resume above: gating a new job
            # against a stale self._last_snapshot could let a door opened (or
            # E-STOP activated) since the last poll go unnoticed. Always
            # refresh_status() live before the gate decides.
            snapshot = self.refresh_status()
            gate_decision = self._gate.plan(job, self._cell_state(), snapshot)
            result = decision_to_dict(gate_decision)
            result["mode"] = "gate-only"
            if job.phase is JobPhase.ABORT:
                # the shared gate always lets an abort through, but THIS topic only answers a question: it stops nothing
                result["forwarded"] = False
                result["reason"] = "abort acknowledged by the gate only - nothing was stopped; publish cmd/feed_hold to stop the machine"
            return self._answer(key, MqttPublish(result_topic, json.dumps(result), qos=RESULT_QOS))
        except Exception as error:  # noqa: BLE001
            _LOG.exception("cmd/job failed")
            failure = {"allowed": False, "reason": f"the job could not be handled: {type(error).__name__}"}
            return self._answer(key, MqttPublish(result_topic, json.dumps(failure), qos=RESULT_QOS))

    def _answer(self, key: str, publish: MqttPublish) -> MqttPublish:
        self._intake.remember(key, publish.payload)  # a store that fails is logged, never a lost answer
        return publish


class MessageDispatcher(SharedMessageDispatcher):
    """Takes the messages off the network thread: a status query waiting on the serial port must not hold up the MQTT keep-alive, and a stop must not wait behind anything.

    Ordinary commands run one at a time, in order, on one lane; the stop commands (`STOP_VERBS`) run on a second lane.
    """

    def __init__(self, bridge: object, stop_verbs: frozenset[str] = STOP_VERBS, **limits: int) -> None:
        super().__init__(bridge, TOPIC_PREFIX, stop_verbs, **limits)  # type: ignore[arg-type]
        guard = getattr(bridge, "global_stop", None)
        self._global_stop = guard if isinstance(guard, GlobalStopGuard) else None

    def on_message(self, client: object, userdata: object, message: object) -> None:
        # the announcement of the global stop is retained: it is the state, not a replay, so it is read before the retained check of the shared dispatcher
        guard = self._global_stop
        if guard is not None and guard.enabled and getattr(message, "topic", None) == guard.topic:
            guard.observe(bytes(message.payload))  # type: ignore[attr-defined]
            return
        super().on_message(client, userdata, message)


def run_forever(
    bridge: CncMqttBridge,
    host: str,
    port: int = 1883,
    client_id: str = "hydra-umc-bridge-cnc",
    *,
    max_connect_attempts: int = 5,
    connect_retry_delay_seconds: float = 2.0,
    username: str | None = None,
    password: str | None = None,
    hardening: BridgeHardening | None = None,
    heartbeat_interval_s: float | None = None,
) -> None:
    """Connect to a real HYDRA-UMC-MQTT-BROKER and dispatch forever.

    The only place this module imports paho-mqtt - lazily, so the rest of
    this module (and every test) works on a host without it installed.
    The initial connect is retried (see connect_with_retry()) - once
    connected, paho-mqtt's own loop_forever() already handles a
    mid-session drop/reconnect on its own, so only the first connect
    needed this.

    `username`/`password` are optional (matching
    HYDRA-UMC-MQTT-BROKER's own `MQTT_AUTH_JSON` authentication, which is
    itself opt-in) - a broker deployed with authentication required had no
    way to be reached from here at all before this. `password` is only
    meaningful together with `username`; a caller supplying `password`
    alone almost certainly meant to set both, so that combination is
    rejected rather than silently connecting unauthenticated.

    The bridge announces itself on `availability`: "online" once connected, and
    the broker publishes "offline" (the Last Will) if the connection is lost.

    `heartbeat_interval_s` (default: `HYDRA_UMC_CNC_HEARTBEAT_S`, off when unset) publishes the state every that many seconds; see heartbeat.py.
    """

    if password is not None and username is None:
        raise ValueError("password was given without a username - MQTT credentials need both")

    # the limits of the transport are off unless the settings (the file of the service, else its environment) switch them on: see hydra_umc_sdk.bridge_transport.BridgeHardening
    hardening = hardening if hardening is not None else hardening_from_environment(GLOBAL_STOP_ENVIRONMENT_NAME)
    dispatcher = MessageDispatcher(bridge, **hardening.dispatcher_kwargs())  # type: ignore[arg-type]  # the keywords are ints; the stop verbs stay the default
    guard = getattr(bridge, "global_stop", None)  # a bridge object that is not one of ours has none: nothing to follow
    interval = heartbeat_interval_s if heartbeat_interval_s is not None else interval_from_environment()
    heartbeat: StateHeartbeat | None = None
    try:
        client = open_bridge_client(
            host,
            port,
            client_id=client_id,
            topic_prefix=TOPIC_PREFIX,
            dispatcher=dispatcher,
            username=username,
            password=password,
            max_connect_attempts=max_connect_attempts,
            connect_retry_delay_seconds=connect_retry_delay_seconds,
            on_connected=follow_on_connect(guard) if isinstance(guard, GlobalStopGuard) else None,
            **hardening.connect_kwargs(),
        )
        if interval > 0.0:
            heartbeat = StateHeartbeat(
                lambda: bridge.handle_message(f"{TOPIC_PREFIX}cmd/status", b""),
                lambda publish: client.publish(publish.topic, publish.payload, qos=getattr(publish, "qos", 0), retain=publish.retain),  # type: ignore[attr-defined]
                interval,
            )
            heartbeat.start()
        client.loop_forever()  # type: ignore[attr-defined]
    finally:
        if heartbeat is not None:
            heartbeat.stop()
        dispatcher.close(wait=False)
