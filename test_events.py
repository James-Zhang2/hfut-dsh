"""Test the event converter without executing login or starting a server."""

import ast
import json
import pathlib
import unittest

tree = ast.parse(
    pathlib.Path(__file__).with_name("dsh-hfut").read_text(encoding="utf-8")
)
tree.body = [
    node
    for node in tree.body
    if isinstance(node, ast.FunctionDef) and node.name == "message_events"
]
exec(compile(tree, "dsh-hfut", "exec"))


class Events(unittest.TestCase):
    def test_partial(self):
        with self.assertRaises(ValueError):
            message_events({"type": "message", "content": [], "stop_reason": None})

    def test_blocks(self):
        msg = dict(
            type="message",
            stop_reason="tool_use",
            usage={"output_tokens": 12},
            content=[
                dict(type="thinking", thinking="fixture", signature="sig"),
                dict(type="text", text="测试" * 600),
                dict(
                    type="tool_use", id="call1", name="read", input={"path": "示例.txt"}
                ),
            ],
        )
        events = [
            json.loads(line[6:])
            for line in message_events(msg).decode().splitlines()
            if line.startswith("data: ")
        ]
        self.assertEqual(events[0]["type"], "message_start")
        self.assertEqual(events[-1], {"type": "message_stop"})
        self.assertEqual(events[-2]["delta"]["stop_reason"], "tool_use")
        ds = [e["delta"] for e in events if e["type"] == "content_block_delta"]
        self.assertEqual(ds[1]["signature"], "sig")
        self.assertEqual("".join(d.get("text", "") for d in ds), "测试" * 600)
        self.assertEqual(json.loads(ds[-1]["partial_json"]), {"path": "示例.txt"})
