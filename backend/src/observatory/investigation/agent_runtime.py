"""Small, thread-safe lifecycle and JSON boundary for Canvas runs.

The watchdog is independent of the worker and of browser polling. A timeout
stops accepting graph patches; it cannot forcibly interrupt an already issued
HTTP request, database computation or Laboratory job.
"""
import json
import logging
import math
import time
from threading import Condition, Event

ACTIVE = {"running", "waiting_approval"}
PROVIDER_TIMEOUT = 150
TOOL_TIMEOUT = 300
APPROVAL_TIMEOUT = 900
logger = logging.getLogger(__name__)


class Stopped(Exception):
    pass


def json_safe(value):
    """Preserve missing numerical values as JSON null, never NaN/Infinity."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_safe(item) for item in value]
    return value


def as_json(value):
    return json.dumps(json_safe(value), ensure_ascii=False, default=str,
                      separators=(",", ":"), allow_nan=False)


class RunLifecycle:
    def __init__(self):
        self.events = []
        self.stop = Event()
        self.condition = Condition()
        self.status = "running"
        self.pending = None
        self.approval = None
        self.created = time.monotonic()
        self.finished = None
        self.phase = "Avvio"
        self.phase_started = self.created
        self.phase_limit = PROVIDER_TIMEOUT

    def check(self):
        if self.stop.is_set():
            raise Stopped()

    def begin_phase(self, label, timeout):
        with self.condition:
            self.check()
            self.phase = label
            self.phase_started = time.monotonic()
            self.phase_limit = timeout
            self.condition.notify_all()

    def emit(self, kind, **data):
        # Serialize *before* admitting an event. A poisonous event must not
        # cause every subsequent GET with the same cursor to fail.
        event = json.loads(as_json({"kind": kind, **data}))
        with self.condition:
            self.check()
            event["seq"] = len(self.events) + 1
            self.events.append(event)

    def finish(self, status, message):
        with self.condition:
            if self.finished is not None:
                return
            self.finished = time.monotonic()
            self.status = status
            self.pending = None
            self.events.append({"seq": len(self.events) + 1, "kind": "final", "message": message})
            self.stop.set()
            self.condition.notify_all()

    def cancel(self):
        self.finish("stopped", "Indagine interrotta. I nodi già ricevuti restano nel Canvas. "
                    "Una richiesta o un calcolo già avviato potrebbe terminare in background.")

    def watch(self):
        with self.condition:
            while self.finished is None:
                remaining = self.phase_started + self.phase_limit - time.monotonic()
                if remaining > 0:
                    self.condition.wait(timeout=remaining)
                    continue
                logger.warning("Canvas AI: watchdog phase=%s timeout=%s", self.phase, self.phase_limit)
                self.finish("error", f"Tempo massimo superato: {self.phase}. "
                            "L’agente non avvierà altre operazioni. "
                            "I nodi ricevuti restano disponibili; un’operazione già in corso potrebbe terminare in background.")

    def snapshot(self, after=0):
        with self.condition:
            end = self.finished if self.finished is not None else time.monotonic()
            cursor = min(max(0, after), len(self.events))
            return {"state": self.status, "events": self.events[cursor:],
                    "cursor": len(self.events), "pending": json.loads(as_json(self.pending)),
                    "phase": self.phase, "phase_elapsed_s": round(max(0, end - self.phase_started), 1),
                    "phase_limit_s": self.phase_limit}
