"""Regression tests for the agent control channel, without OpenAI or a corpus."""
import json
import threading
import time
import unittest

from observatory.investigation.agent_runtime import RunLifecycle, Stopped, as_json


class TestCanvasAgentRuntime(unittest.TestCase):
    def test_patch_with_nonfinite_result_cannot_poison_polling(self):
        run = RunLifecycle()
        run.emit("patch", result={"rows": [{"value": float("nan")},
                                           {"value": float("inf")}, {"value": 7.0}]})
        run.emit("tool_result", message="ok")
        snap = run.snapshot()
        encoded = json.dumps(snap, allow_nan=False)
        self.assertEqual(json.loads(encoded)["events"][0]["result"]["rows"],
                         [{"value": None}, {"value": None}, {"value": 7.0}])
        self.assertEqual(run.snapshot(after=1)["events"][0]["seq"], 2)

    def test_unresponsive_step_times_out_without_client_polling(self):
        run = RunLifecycle()
        run.begin_phase("OpenAI", .03)
        watchdog = threading.Thread(target=run.watch, daemon=True)
        watchdog.start()
        watchdog.join(timeout=1)
        self.assertFalse(watchdog.is_alive())
        self.assertEqual(run.snapshot()["state"], "error")
        self.assertIn("Tempo massimo", run.snapshot()["events"][-1]["message"])
        with self.assertRaises(Stopped):
            run.emit("patch", node={"id": "late"})

    def test_cancel_is_immediate_and_final_event_is_unique(self):
        run = RunLifecycle()
        run.begin_phase("tool", 300)
        watchdog = threading.Thread(target=run.watch, daemon=True)
        watchdog.start()
        run.emit("patch", node={"id": "ready"})
        run.cancel()
        run.finish("completed", "late completion")
        watchdog.join(timeout=1)
        self.assertFalse(watchdog.is_alive())
        result = run.snapshot()
        self.assertEqual(result["state"], "stopped")
        self.assertEqual([e["kind"] for e in result["events"]], ["patch", "final"])

    def test_new_phase_resets_deadline_and_progress_visible(self):
        run = RunLifecycle()
        run.begin_phase("first", .03)
        run.begin_phase("second", 1)
        watchdog = threading.Thread(target=run.watch, daemon=True)
        watchdog.start()
        time.sleep(.06)
        self.assertEqual(run.snapshot()["state"], "running")
        self.assertEqual(run.snapshot()["phase"], "second")
        self.assertEqual(run.snapshot()["phase_limit_s"], 1)
        run.finish("completed", "done")
        watchdog.join(timeout=1)

    def test_context_serialization_replaces_nonfinite_not_valid_values(self):
        self.assertEqual(json.loads(as_json({"numbers": [float("-inf"), None, 0, 3.5]})),
                         {"numbers": [None, None, 0, 3.5]})
