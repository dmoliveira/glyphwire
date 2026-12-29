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

    def test_fallback_is_reported_without_exposing_text(self):
        state = start("claude", "filtered")
        with self.assertRaisesRegex(
            ValueError, "^received original result during compaction check$"
        ):
            state.receive(followup(state, state.source))
        self.assertNotIn("restored", state.stats)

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


class AdditionalClients(unittest.TestCase):
    def gemini(self, state, reply=None):
        from bench.provider_fixtures import GEMINI

        msg = {
            "systemInstruction": {"parts": [{"text": SKILL}]},
            "contents": [{"role": "user", "parts": [{"text": PROMPT}]}],
            "tools": [{"functionDeclarations": [{"name": GEMINI}]}],
        }
        if reply is not None:
            msg["contents"].extend(
                [
                    {
                        "role": "model",
                        "parts": [{"functionCall": {"name": GEMINI, "id": "gwtest", "args": {}}}],
                    },
                    {
                        "role": "user",
                        "parts": [
                            {
                                "functionResponse": {
                                    "name": GEMINI,
                                    "id": "gwtest",
                                    "response": {"output": reply},
                                }
                            }
                        ],
                    },
                ]
            )
        return msg

    def test_gemini_preserves_untrusted_boundary(self):
        from bench.provider_fixtures import END, START

        for n in (12, 128):
            for mode in ("control", "filtered"):
                state = Check("gemini", mode, len, n)
                self.assertFalse(state.receive(self.gemini(state)))
                data = state.source if mode == "control" else state.filtered
                for reply in (data, data + END, START + data, START + data[:-1] + END):
                    with self.assertRaises(ValueError):
                        state.receive(self.gemini(state, reply))
                valid = self.gemini(state, START + data + END)
                self.assertTrue(state.receive(valid))
                self.assertTrue(state.stats["untrusted_context"])
                self.assertTrue(state.stats["skill_in_request"])

    def test_gemini_needs_matching_id_and_skill(self):
        from bench.provider_fixtures import END, START

        state = Check("gemini", "filtered", len)
        packet = self.gemini(state)
        packet.pop("systemInstruction")
        with self.assertRaises(ValueError):
            state.receive(packet)
        state.receive(self.gemini(state))
        reply = self.gemini(state, START + state.filtered + END)
        reply["contents"][-1]["parts"][0]["functionResponse"]["id"] = "another"
        with self.assertRaises(ValueError):
            state.receive(reply)

    def test_copilot_tool_profiles(self):
        from bench.provider_fixtures import COPILOT, OPEN, chat_events

        tool = {"type": "function", "function": {"name": COPILOT}}
        other = {"type": "function", "function": {"name": "not_the_demo"}}
        for host, tools, prompt in (
            ("copilot", [other, tool], SKILL + "\n" + PROMPT),
            ("copilot-only", [tool], PROMPT),
        ):
            for n in (12, 128):
                for mode in ("control", "filtered"):
                    state = Check(host, mode, len, n)
                    initial = dict(
                        stream=True, tools=tools, messages=[dict(role="user", content=prompt)]
                    )
                    self.assertFalse(state.receive(initial))
                    self.assertEqual(state.stats["tool_count"], len(tools))
                    self.assertEqual(state.stats["skill_in_request"], host == "copilot")
                    initial["messages"].extend(
                        [
                            dict(
                                role="assistant",
                                tool_calls=[
                                    dict(
                                        type="function",
                                        id="call_ci",
                                        function=dict(name=COPILOT, arguments="{}"),
                                    )
                                ],
                            ),
                            dict(
                                role="tool",
                                tool_call_id="call_ci",
                                content=state.filtered if mode == "filtered" else state.source,
                            ),
                        ]
                    )
                    self.assertTrue(state.receive(initial))
                    self.assertTrue(state.stats["restored"])
        self.assertIn(COPILOT.encode(), chat_events(COPILOT, False))
        self.assertNotIn(OPEN.encode(), chat_events(COPILOT, False))
        self.assertIn(b"ID 7", chat_events(COPILOT, True))

    def test_copilot_wrong_tool_set_or_missing_skill(self):
        from bench.provider_fixtures import COPILOT

        tool = {"type": "function", "function": {"name": COPILOT}}
        other = {"type": "function", "function": {"name": "other"}}
        for host, tools, prompt in (
            ("copilot", [other, tool], PROMPT),
            ("copilot", [tool, tool], SKILL + PROMPT),
            ("copilot-only", [tool, other], PROMPT),
            ("copilot-only", [tool], SKILL + PROMPT),
        ):
            with self.assertRaises(ValueError):
                Check(host, "filtered", len).receive(
                    dict(stream=True, tools=tools, messages=[dict(role="user", content=prompt)])
                )

    def test_opencode_auxiliary_request_is_counted(self):
        from bench.provider_fixtures import OPEN

        state = Check("opencode", "filtered", len)
        aux = dict(stream=True, messages=[dict(role="user", content=PROMPT)])
        self.assertEqual(state.receive(aux), "auxiliary")
        self.assertGreater(state.stats["auxiliary_probe"], 0)
        with self.assertRaises(ValueError):
            state.receive(aux)
        body = dict(**aux, tools=[{"type": "function", "function": {"name": OPEN}}])
        self.assertFalse(state.receive(body))
        body["messages"].extend(
            [
                dict(
                    role="assistant",
                    tool_calls=[
                        {
                            "type": "function",
                            "id": "call_ci",
                            "function": {"name": OPEN, "arguments": "{}"},
                        }
                    ],
                ),
                dict(role="tool", tool_call_id="not-ci", content=state.filtered),
            ]
        )
        with self.assertRaises(ValueError):
            state.receive(body)
        body["messages"][-1]["tool_call_id"] = "call_ci"
        self.assertTrue(state.receive(body))
        self.assertEqual(state.n, 2)

    def test_auxiliary_request_cannot_carry_tool_data(self):
        state = Check("opencode", "control", len)
        with self.assertRaises(ValueError):
            state.receive(
                dict(
                    stream=True,
                    messages=[
                        dict(role="user", content=PROMPT),
                        dict(role="tool", content=state.source),
                    ],
                )
            )

    def test_legacy_array_rejection_is_not_valid_delivery(self):
        legacy = Check("gemini", "legacy-array", len)
        self.assertTrue(legacy.source.startswith("["))
        official = Check("gemini", "control", len)
        self.assertEqual(json.loads(official.source), {"checks": json.loads(legacy.source)})
        for state in (legacy, official):
            state.receive(self.gemini(state))
        packet = self.gemini(legacy, "absent")
        reply = packet["contents"][-1]["parts"][0]["functionResponse"]
        with self.assertRaises(ValueError):
            legacy.receive(packet)
        reply["response"] = {"error": "tool error"}
        with self.assertRaises(ValueError):
            legacy.receive(packet)
        reply["response"] = {"error": "invalid_type expected record at structuredContent"}
        with self.assertRaises(ValueError):
            official.receive(packet)
        self.assertTrue(legacy.receive(packet))
        self.assertTrue(legacy.stats["legacy_rejected"])
        self.assertNotIn("restored", legacy.stats)
        for host, count in (("codex", 12), ("gemini", 128)):
            with self.assertRaises(ValueError):
                Check(host, "legacy-array", len, count)
