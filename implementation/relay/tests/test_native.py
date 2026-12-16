"""Native tool schema, strict decoding and actual Studio integration without code execution."""
import json
import unittest
from field import native, repository
from field.studio import Studio, BASIC, SPECIAL


QUEUE = "relay/queue.py"
TEST = "tests/test_repair.py"


def call(name, identifier="one", **fields):
    return dict(id=identifier, type="function", function=dict(name=name, arguments=json.dumps(fields)))


def raw(value):
    item = call("list")
    item["function"]["arguments"] = value
    return item


class Native(unittest.TestCase):
    def test_same_ordinary_tools_specialist_separation_and_fresh_schema(self):
        base = ["list", "read", "symbol", "lines", "search", "diff", "write_file", "check",
                "submit", "escalate", "stop"]
        for arm in "ABCDEF":
            desk = Studio("L3-01", arm)
            schema = native.definitions(desk.tools)
            self.assertEqual([entry["function"]["name"] for entry in schema],
                             base + (list(SPECIAL) if arm in "EF" else []))
            self.assertNotIn("T.FAULTS.", json.dumps(schema))
            for entry in schema:
                self.assertEqual(entry["type"], "function")
                self.assertFalse(entry["function"]["parameters"]["additionalProperties"])
            schema[1]["function"]["parameters"]["properties"].clear()
            self.assertNotEqual(schema, native.definitions(desk.tools))
        with self.assertRaises(ValueError):
            native.definitions(["unknown"])

    def test_batch_read_optional_check_and_isolated_queries(self):
        read = call("read", paths=[QUEUE, TEST])
        other = call("read", "two", paths=["README.md"])
        check = call("check", "three")
        self.assertEqual(native.decode_calls([read], "base"), dict(action="read", paths=[QUEUE, TEST]))
        for tail, name in (([], "read"), ([check], "inspection")):
            self.assertEqual(native.decode_calls([read, other] + tail, "base"),
                             dict(action=name, paths=[QUEUE, TEST, "README.md"]))
        self.assertEqual(native.decode_calls([check], "base"), dict(action="check"))
        for fn, fields in [("symbol", dict(path=QUEUE, symbol="choose")),
                           ("lines", dict(path=QUEUE, start=1, end=4))]:
            self.assertEqual(native.decode_calls([call(fn, **fields)], "base"), dict(action="read", **fields))

    def test_bad_batch_never_grants_a_prefix(self):
        read, write = call("read", paths=[QUEUE]), call("write_file", path=TEST, source="x")
        check = call("check", "two")
        for batch in ([check, read], [read, check, call("check", "three")],
                      [write, check], [write, call("submit", "two", handoff="done")],
                      [write, call("write_file", "two", path=TEST, source="y")],
                      [read, call("read", "two", paths=["../not-issued"])],
                      [call("symbol", path=QUEUE, symbol="choose"), check],
                      [read, call("stop", "two")], [write, call("read", "two", paths=[TEST])],
                      [read, call("read", paths=[TEST])]):
            with self.subTest(batch=batch), self.assertRaises(ValueError):
                native.decode_calls(batch, "base")

    def test_shape_types_escapes_and_unknown_commands(self):
        invalid = [
            None, [], (), {}, [None], [{}], [dict(call("check"), index=0)],
            [dict(call("check"), id=2)], [dict(call("check"), id="")],
            [dict(call("check"), id="one\ntwo")], [dict(call("check"), type="shell")],
            [dict(call("check"), function={"name": [], "arguments": "{}"})],
            [call("plan", extra=True)], [call("check", result="pass")], [call("patch", edits=[])],
            [call("read", paths=["../not-issued"])], [call("read", paths=QUEUE)],
            [call("read", paths=[])], [call("read", paths=[[]])],
            [call("write_file", path=TEST)], [call("write_file", path=TEST, source=False)],
            [call("write_file", path=TEST, source="\ud800")], [call("write_file", path=TEST, source="\0")],
            [call("write_file", path="README.md", source="bad")],
            [call("write_file", path=TEST, source="z" * (repository.MAX_SOURCE + 1))],
            [call("submit", handoff=" ")], [call("submit", handoff="done", revision="fake")],
            [call("escalate", question="?", to="somebody else")], [call("remember", key="writer", text="x")],
            [call("lines", path=TEST, start=False, end=1)], [call("lines", path=TEST, start=2, end=1)],
            [call("lines", path=TEST, start=0, end=1)], [call("impact", paths=[None])],
            [call("inspection", paths=[QUEUE])], [call("read", paths=[TEST], role="admin")],
        ]
        for value in (None, {}, '{"action":"inspect","action":"inspect"}', '[]', 'NaN', '{', 'null', '1'):
            invalid.append([raw(value)])
        for i, batch in enumerate(invalid):
            with self.subTest(index=i), self.assertRaises(ValueError):
                native.decode_calls(batch, "current")
        with self.assertRaises(ValueError):
            native.decode_calls([call("brief")], "current", BASIC)

    def test_full_file_source_and_evidence_stay_revision_bound(self):
        desk = Studio("L3-01", "A")
        desk.opening()
        base = desk.revision
        source = "a = 'literal \\n and END_WRITE'\n# π\n"
        change = native.decode_calls([
            call("write_file", path=QUEUE, source=source),
            call("write_file", "b", path=TEST, source="# exact text, no final newline")], base, desk.tools)
        self.assertEqual(change["base"], base)
        self.assertEqual(change["edits"][0]["text"], source)
        self.assertTrue(desk.act(change)["ok"])
        self.assertEqual(desk.tree[QUEUE], source)
        self.assertFalse(desk.tree[TEST].endswith("\n"))
        self.assertEqual(desk.act(change)["error_code"], "stale")
        stale = native.decode_calls([call("submit", handoff="old")], base)
        self.assertEqual(desk.act(stale)["error_code"], "stale")
        check = desk.act(native.decode_calls([call("check")], desk.revision))
        self.assertFalse(check["check"]["executed"])
        submit = native.decode_calls([call("submit", handoff="unverified")], desk.revision)
        self.assertEqual(desk.act(submit)["state"], "submitted")

    def test_authority_and_test_only_remain_desk_owned(self):
        for task in ("L3-09", "L3-10"):
            desk = Studio(task, "E")
            desk.opening()
            proposal = native.decode_calls([call("write_file", path=QUEUE, source="x")], desk.revision)
            self.assertFalse(desk.act(proposal)["ok"])
            self.assertEqual(desk.revision, desk.ticket["revision"])
            if task == "L3-10":
                escalation = native.decode_calls([call("escalate", question="Which cutoff?")], desk.revision)
                self.assertEqual(desk.act(escalation)["escalation"]["to"], "circulation lead")

    def test_specialist_tools_and_proposal_aggregation_without_applying(self):
        desk = Studio("L3-01", "E")
        desk.opening()
        base = desk.revision
        files = [dict(files=[dict(path=QUEUE, source=f"x = {i}\n")]) for i in range(4)]
        for name in ("policy", "brief", "plan", "reflect", "impact", "diff", "list"):
            self.assertTrue(desk.act(native.decode_calls([call(name)], base, desk.tools))["ok"])
        for item in (call("remember", key="decision", text="Inspect consumer"), call("search", text="choose")):
            self.assertTrue(desk.act(native.decode_calls([item], base, desk.tools))["ok"])
        proposal = native.decode_calls([call("explore", options=files, pick=2)], base, desk.tools)
        result = desk.act(proposal)
        self.assertTrue(result["selection_withheld"])
        self.assertEqual(len(result["trials"]), 4)
        self.assertEqual(desk.revision, base)
        for option in (call("explore", options=[]), call("explore", options=files, pick=True),
                       call("explore", options=files, pick=4), call("explore", options=[dict(files=[])])):
            with self.assertRaises(ValueError):
                native.decode_calls([option], base)


if __name__ == "__main__":
    unittest.main()

