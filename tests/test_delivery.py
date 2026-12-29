"""Negative controls for the optional CLI-to-loopback integration check."""

import json
import tomllib
import unittest
from pathlib import Path

from bench.codex_client import _config
from bench.delivery import PROMPT, SKILL, TOOL, Check, anthropic, responses
from glyphwire.compact import expand_compact


def start(host, mode="filtered", rows=12):
    state = Check(host, mode, len, rows)
    initial = {"stream": True, "system": SKILL}
    if host == "codex":
        initial.update(
            input=[{"role": "user", "content": PROMPT}],
            tools=[{"name": "mcp__glyphwire", "tools": [{"name": "checks"}]}],
        )
    else:
        initial.update(messages=[{"role": "user", "content": PROMPT}], tools=[{"name": TOOL}])
    if state.receive(initial):
        raise ValueError("unexpected final response")
    return state


def followup(state, text, *, identifier=None):
    if state.host == "codex":
        return dict(
            stream=True,
            input=[
                dict(
                    type="function_call",
                    name="checks",
                    namespace="mcp__glyphwire",
                    call_id="call_ci",
                    arguments="{}",
                ),
                dict(
                    type="function_call_output",
                    call_id=identifier or "call_ci",
                    output=[dict(type="input_text", text=text)],
                ),
            ],
        )
    return dict(
        stream=True,
        messages=[
            dict(
                role="assistant",
                content=[dict(type="tool_use", name=TOOL, id="toolu_gw", input={})],
            ),
            dict(
                role="user",
                content=[
                    dict(
                        type="tool_result",
                        tool_use_id=identifier or "toolu_gw",
                        content=[dict(type="text", text=text)],
                    )
                ],
            ),
        ],
    )


class DeliveryTests(unittest.TestCase):
    def test_paired_fixture_shape_and_exact_messages(self):
        for host in ("codex", "claude", "dsh"):
            for size in (12, 128):
                for mode in ("control", "filtered"):
                    with self.subTest(host=host, size=size, mode=mode):
                        state = start(host, mode, size)
                        self.assertEqual(len(json.loads(state.source)), size)
                        self.assertEqual(expand_compact(state.filtered, "tree"), state.source)
                        text = state.source if mode == "control" else state.filtered
                        reply = followup(state, text)
                        self.assertTrue(state.receive(reply))
                        self.assertEqual(state.stats["content_bytes"], len(text.encode()))
                        self.assertGreater(
                            state.stats["raw_followup_probe"], state.stats["compact_followup_probe"]
                        )
                        with self.assertRaises(ValueError):
                            state.receive(reply)

    def test_mismatched_id_wrong_data_and_truncation(self):
        for host in ("codex", "claude", "dsh"):
            state = start(host)
            for reply in [
                followup(state, state.filtered, identifier="not-ours"),
                followup(state, state.filtered[:-1]),
                followup(state, state.source),
                dict(followup(state, state.filtered), system=state.source),
                dict(followup(state, "wrong"), system=state.filtered),
            ]:
                with self.assertRaises(ValueError):
                    state.receive(reply)

    def test_deepseek_requires_observed_project_skill(self):
        state = Check("dsh", "control", len)
        with self.assertRaisesRegex(ValueError, "project skill"):
            state.receive(dict(stream=True, messages=[PROMPT], tools=[dict(name=TOOL)]))

    def test_denial_has_no_data(self):
        state = start("codex", "denied")
        text = "MCP tool call requires approval"
        with self.assertRaises(ValueError):
            state.receive(dict(followup(state, text), system=state.filtered))
        self.assertTrue(state.receive(followup(state, text)))
        self.assertTrue(state.stats["denied"])
        self.assertNotIn("restored", state.stats)

    def test_expected_call_and_response_errors(self):
        state = start("claude")
        payload = followup(state, state.filtered)
        payload["messages"][1]["content"][0]["is_error"] = True
        with self.assertRaises(ValueError):
            state.receive(payload)
        payload = followup(state, state.filtered)
        payload["messages"][0]["content"][0]["input"] = {"unknown": True}
        with self.assertRaises(ValueError):
            state.receive(payload)

    def test_fixture_waits_skip_old_experiments(self):
        servers = {"glyphwire": (["launcher", "arg"], "checks")}
        for required in (False, True):
            config = tomllib.loads(_config(Path("example"), {}, servers, required=required))
            entry = config["mcp_servers"]["glyphwire"]
            self.assertIs(entry.get("required", False), required)
            self.assertNotIn("tools", entry)

    def test_fixed_events_are_read_only(self):
        for generator in (anthropic, responses):
            events = [json.dumps(e) for e in generator("test", False, "unused")]
            self.assertTrue(any("checks" in e for e in events))
            self.assertFalse(any("shell" in e for e in events))
            final = [json.dumps(e) for e in generator("test", True, "DENIED")]
            self.assertTrue(any("DENIED" in e for e in final))
            self.assertFalse(any("checks" in e for e in final))
