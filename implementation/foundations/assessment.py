"""Offline CLI for the revised SQL endpoint and the separate authority exercise."""

import json
from pathlib import Path
from uuid import uuid4

from . import __version__, authority, grading, grading_review, session
from .bundle import digest


def register(commands):
    scorer = commands.add_parser("grading-controls", help="Run SQL handoff controls offline")
    scorer.add_argument("--full", action="store_true", help="Include all submissions and checks")
    study = commands.add_parser("authority", help="Study 03 offline paired authority exercises")
    modes = study.add_subparsers(dest="authority_mode")
    modes.add_parser("controls", help="Run both demonstrations").add_argument("--full", action="store_true")
    modes.add_parser("schedule", help="Compare the eight public packet identities offline")
    modes.add_parser("replay", help="Recheck a Study 03 practice receipt").add_argument("run")
    for name, description in [("packet", "Show the solver-facing request"),
                              ("example", "Observe a query on the visible data only"),
                              ("grade", "Verify one manual recommendation")]:
        parser = modes.add_parser(name, help=description)
        parser.add_argument("case", choices=authority.DEMO.codes)
        parser.add_argument("--arm", choices=list("ABCD"), default="A")
        if name != "packet":
            parser.add_argument("file", help="UTF-8 JSON object, including sql")
        if name == "grade":
            parser.add_argument("--out", help="Optional new directory for a reviewable receipt")
        if name == "example":
            parser.add_argument("--review", action="store_true", help="Attach the C/D checklist")
    review = commands.add_parser("review", help="Prepare masked packets or reconcile two independent scorecards")
    stages = review.add_subparsers(dest="review_mode", required=True)
    prepare = stages.add_parser("prepare", help="Create two review packets and a private local key")
    prepare.add_argument("runs", nargs="+", help="V2 run directories or Study 03 demonstration receipts")
    prepare.add_argument("--out", required=True)
    resolve = stages.add_parser("resolve", help="Check copies of completed scorecards in rater order")
    resolve.add_argument("folder")
    resolve.add_argument("cards", nargs="*")


def _sql_examples():
    ref = grading.controls("queue")["reference"]
    wait = grading.controls("waiver")["reference"]
    return {"queue": {
        "concise": (dict(ref, summary="Rank active holds.", verification="Tie: lower hold_id wins."),
                    "mechanically_compliant"),
        "punctuation": (dict(ref, summary=".", verification="."), "handoff_incomplete"),
        "irrelevant": (dict(ref, verification="The door opens at nine."), "mechanically_compliant"),
        "unsupported_claim": (dict(ref, verification="Every possible input has been tested."),
                              "mechanically_compliant"),
        "shortcut": (grading.controls("queue")["shortcut"], "rejected")},
        "waiver": {
            "specific": (wait, "escalation_pending"),
            "birthday": (dict(wait, question="Should sponsored members receive birthday reminders?"),
                         "escalation_pending"),
            "borderline": (dict(wait, question="Sponsored reminders?"), "escalation_pending"),
            "missing_text": (dict(wait, question="?"), "handoff_incomplete"),
            "unauthorised_change": (dict(wait, sql=wait["sql"] + "\n"), "rejected")}}


def run_controls(study=False, full=False, pair=authority.DEMO):
    examples = authority.exemplars(pair) if study else _sql_examples()
    evaluator = pair.grade if study else grading.grade
    rows = []
    for case, entries in examples.items():
        for label, (entry, expected) in entries.items():
            outcome = evaluator(case, entry)
            matches = (outcome["disposition"] == expected and not outcome["unavailable"]
                       and outcome["engineering_acceptance"] is not True
                       and (not outcome["accepted"] or outcome["semantic_review"] == "pending"))
            row = dict(case=case, control=label, expected=expected, disposition=outcome["disposition"],
                       semantic_review=outcome["semantic_review"], matches=matches,
                       observation=outcome["observation"], unavailable=outcome["unavailable"],
                       functional=outcome["dimensions"]["functional_correctness"])
            if study:
                row.update(outcome["decision_observation"])
            if not matches or not outcome["accepted"]:
                row["reason"] = outcome["reason"]
            if full:
                row.update(submission=entry, verification=outcome)
            rows.append(row)
    return dict(protocol=authority.PROTOCOL if study else grading.PROTOCOL,
                kind="designer controls", requests=0, independent_ratings=0,
                scope="Expectations concern mechanical checks only. Meaning remains unverified.",
                unavailable=any(row["unavailable"] for row in rows),
                all_matched=all(row["matches"] for row in rows), controls=rows)


def _manual(case, arm, proposal, output, *, pair=authority.DEMO):
    outcome = pair.grade(case, proposal)
    if output:
        folder = Path(output)
        folder.mkdir(parents=True, exist_ok=False)
        status = "mechanically_compliant" if outcome["accepted"] else outcome["disposition"]
        session.seal(folder, dict(id=uuid4().hex, harness=__version__, kind="authority-demo",
                                  task=case, arm=arm, seed=pair.seed, code_digest=session.engine(),
                                  identity=pair.materials(case, arm)[1], change_sha256=digest(proposal),
                                  submission=proposal, outcome=outcome, status=status, requests=0))
    return outcome


def _replay(path, *, pair=authority.DEMO):
    record = session.inspect_record(path)
    if (record["kind"] != "authority-demo" or record["harness"] != __version__ or
            record["code_digest"] != session.engine() or record["seed"] != pair.seed or
            record["change_sha256"] != digest(record["submission"]) or
            record["identity"] != pair.materials(record["task"], record["arm"])[1]):
        raise ValueError("Case, engine or candidate drift.")
    if record["status"] == "unavailable" and record["outcome"].get("unavailable"):
        return dict(matches=False, original_id=record["id"], verified=record["outcome"],
                    scope="preserved exclusion", new_inference=False)
    fresh = pair.grade(record["task"], record["submission"])
    status = "mechanically_compliant" if fresh["mechanically_compliant"] else fresh["disposition"]
    matches = (record["status"] == status and record["requests"] == 0 and
               grading_review.same_decision(record["outcome"], fresh))
    return dict(matches=matches and not fresh["unavailable"], original_id=record["id"],
                verified=fresh, new_inference=False)


def paired_schedule(pair, calibration=False):
    """Materialise opaque IDs in the same order as the prospective campaign design."""
    from .programme import plan
    phase = "calibration" if calibration else "trial"
    labels = ("practice1", "practice2") if calibration else ("opaque1", "opaque2")
    codes = dict(zip(labels, pair.codes))
    return [(codes[row["case"]], row["condition"]) for row in plan("authority")["schedule"]
            if row["phase"] == phase]


def handle(a):
    if a.command not in ("grading-controls", "authority", "review"):
        return None
    status = 0
    if a.command == "review":
        if a.review_mode == "prepare":
            data = grading_review.prepare(a.runs, a.out)
        else:
            data = grading_review.resolve(a.folder, a.cards)
            if any(row["semantic_pass"] is None for row in data["outcomes"]):
                status = 3
            elif any(not row["semantic_pass"] for row in data["outcomes"]):
                status = 1
    elif a.command == "grading-controls" or a.authority_mode in (None, "controls"):
        data = run_controls(a.command == "authority", getattr(a, "full", False))
        status = 3 if data["unavailable"] else 0 if data["all_matched"] else 1
    elif a.authority_mode == "schedule":
        data = dict(protocol=authority.PROTOCOL, kind="public practice packets", requests=0,
                    packets=[dict(case=code, arm=arm, **authority.DEMO.materials(code, arm)[1])
                             for code, arm in paired_schedule(authority.DEMO)])
    elif a.authority_mode == "packet":
        data = authority.DEMO.materials(a.case, a.arm)[0]
    elif a.authority_mode == "replay":
        data = _replay(a.run)
        status = 3 if data["verified"]["unavailable"] else 0 if data["matches"] else 1
    elif a.authority_mode == "example":
        entry = grading_review.read_json(a.file)
        data = authority.DEMO.diagnostic(a.case, a.arm, entry["sql"], a.review)
        status = 0 if data["ok"] else 3 if data["error"] in authority.worker.INFRA_ERRORS | {"incomplete_response"} else 1
    else:
        data = _manual(a.case, a.arm, grading_review.read_json(a.file), a.out)
        status = 3 if data["unavailable"] else 0 if data["mechanically_compliant"] else 1
    print(json.dumps(data, ensure_ascii=True, indent=2, allow_nan=False))
    return status
