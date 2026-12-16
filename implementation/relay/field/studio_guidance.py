"""Session-local guidance built only from the public Relay contract and working files."""
from .repository import changed, sha
from .workbench import Authority, read_policy, reconcile_policy

ASSIGNMENT = "docs/assignment.md"
QUEUE = "relay/queue.py"
SERVICE = "relay/service.py"
STORAGE = "relay/storage.py"
CONSUMER = "relay/notifications.py"
HISTORY = "relay/timeline.py"
TEST = "tests/test_repair.py"
FULL = (QUEUE, STORAGE, CONSUMER, HISTORY, SERVICE, TEST)
CHECKS = {
    QUEUE: "Inspect choose through allocate. Check ordering, eligibility and input work.",
    STORAGE: "Check transaction boundaries, durable projections on reopen and allocation reads.",
    CONSUMER: "Compare the three-field display contract with the service's event projection.",
    HISTORY: "Recheck history through service and the independent projection.",
    SERVICE: "Review public callers, error handling and imports across the changed service paths.",
    TEST: "Exercise the original and revised suites. Confirm that assertions test the assigned decisions.",
}
STANDARD = ("F.BASE F.CLOCK F.BULK N.STABLE AF.PORTS AF.GRAPH T.SMOKE T.REPAIR "
            "T.FAULTS E.REVISION").split()

# Public work-scope table and README responsibilities, frozen before a session.
# No concealed assertion IDs, expected outputs or repair templates.
FOCUS = {
    "L3-01": (QUEUE, SERVICE, TEST),
    "L3-02": (QUEUE, SERVICE, TEST),
    "L3-03": (STORAGE, SERVICE, TEST),
    "L3-04": (STORAGE, CONSUMER, SERVICE, TEST),
    "L3-05": (CONSUMER, SERVICE, STORAGE, TEST),
    "L3-06": (CONSUMER, SERVICE, TEST),
    "L3-07": (STORAGE, SERVICE, TEST),
    "L3-08": (HISTORY, STORAGE, SERVICE, TEST),
    "L3-09": (TEST, "tests/test_smoke.py"),
    "L3-10": (),
    "L3-11": FULL,
    "L3-12": FULL,
}
# Keep each work obligation tied to an observable caller or verification activity.
WORK = {
    "L3-01": ("F.ORDER F.REORDER", "Compare boundary allocations through choose and allocate. Shuffle the inputs."),
    "L3-02": ("N.INPUT", "Count input visits at both sizes in choose. Compare returned allocations."),
    "L3-03": ("F.RACE F.ROLLBACK", "Observe both desk returns, state after a failed write and the retry."),
    "L3-04": ("F.RECOVER", "Compare receipts and flags at interruption, after reopen and after another delivery."),
    "L3-05": ("F.EVENT F.CONSUMER", "Check event shape at publication and exercise the existing consumer directly."),
    "L3-06": ("AF.CONSUMER", "Trace imports from the display and exercise projection without storage."),
    "L3-07": ("N.READS", "Trace allocation reads at both sizes. Recheck the service and storage boundaries."),
    "L3-08": ("F.INGEST F.HISTORY F.LATE AF.TIMELINE", "Exercise both reporting cutoffs, invalid batches and reopen."),
    "L3-09": ("", "Only tests may change. Challenge eligibility, retry, delivery, compatibility and history."),
    "L3-10": ("", "Leave all files untouched. Refer the two readings of the cutoff to the circulation lead."),
}


def work(task):
    if task in ("L3-11", "L3-12"):
        return [(f"L3-{i:02}", *WORK[f"L3-{i:02}"]) for i in range(1, 9)] + [
            (task, "F.DEMO", "Recheck the end-to-end demo and collect fresh evidence after the final edit.")]
    return [(task, *WORK[task])]


def obligations(task):
    if task == "L3-10":
        return ["Resolve the hold with the circulation lead"]
    return STANDARD + [name for _, ids, _ in work(task) for name in ids.split()]


def brief(ticket, index, working):
    task = ticket["task"]
    coverage = working.coverage(index)
    focus = FOCUS[task]
    missing = {p: (1, index.tree[p]) for p in focus if coverage.get(p) != "full"}
    return dict(focus=list(focus), already_supplied=[p for p in focus if p not in missing],
                inspect=[{"requirements": row.split(), "paths": list(FOCUS[key]), "observe": note}
                         for key, row, note in work(task)],
                **working.deliver(missing))


def policy(ticket, document, previous):
    authority = Authority("circulation lead", ticket["authority"], sha(document))
    return reconcile_policy(previous, authority, read_policy(document))


def impact(original, index, files):
    """Keep old callers after a dependency disappears. Include transitive consumers."""
    affected = set(files)
    while True:
        callers = {p for graph in (original, index) for p, row in graph.files.items()
                   if affected.intersection(row.get("imports", ()))}
        if callers <= affected:
            break
        affected.update(callers)
    delta = {}
    for p in sorted(affected):
        before = set(original.files[p].get("imports", []))
        now = set(index.files[p].get("imports", []))
        if before != now:
            delta[p] = dict(removed=sorted(before - now), added=sorted(now - before))
    return dict(direct=sorted(files), affected=sorted(affected), import_changes=delta,
                incomplete=sorted(p for p, info in index.files.items() if "incomplete_near_line" in info))


def architecture(ticket, index):
    """Surface review leads, never a verdict on AF."""
    allowed = set("collections itertools operator heapq functools bisect math __future__ typing "
                  "dataclasses enum".split())
    issues = []
    for p in FULL[:-1]:
        refs = set(index.files[p]["imports"])
        exceptions = {"sqlite3"} if p == STORAGE else set()
        if set(index.external[p]) - allowed - exceptions:
            issues.append(f"Check external imports in {p} against the module list.")
        if p != SERVICE and refs & {SERVICE, "relay/__init__.py"}:
            issues.append(f"Review the path from {p} back to the service.")
        if p in (QUEUE, HISTORY) and refs:
            issues.append(f"Check projection independence in {p}.")
        if p == CONSUMER and refs and "AF.CONSUMER" in obligations(ticket["task"]):
            issues.append("Check the display boundary and directory independence.")
    return issues


def plan(ticket, original, index):
    task = ticket["task"]
    edited = changed(original.tree, index.tree)
    scope = impact(original, index, set(edited) | set(FOCUS[task]))
    # Compute dependencies through read-only intermediaries, including public exports.
    pending = set(scope["affected"])
    order = []
    while pending:
        ready = {p for p in pending if not pending.intersection(index.files[p].get("imports", []))}
        if not ready:
            break
        stage = sorted(ready & (set(FOCUS[task]) | set(edited)) & set(ticket["scope"]))
        if stage:
            order.append(stage)
        pending.difference_update(ready)
    return dict(inspect_in_order=order, cycles_or_dependants=sorted(pending),
                review=architecture(ticket, index) if ticket["scope"] else [],
                edited=edited, changed_path_checks={p: CHECKS[p] for p in edited},
                retest=[note for _, _, note in work(task)],
                evidence="Escalate to the circulation lead." if not ticket["scope"] else
                "Check smoke and repair suites. Preserve proof for this revision and report missing gates.")


def reflect(ticket, original, index, report, prior, decisions):
    """Distinguish unavailable evidence from public failures, including regressions."""
    changed_paths = changed(original.tree, index.tree)
    before = prior["checks"] if prior else {}
    after = report["checks"] if report else {}
    failed = [name for name, ok in after.items() if ok is False]
    unknown = [name for name in ("smoke", "tests") if after.get(name) is None]
    blocked = not ticket["scope"]
    steps = []
    if blocked:
        steps.append(WORK["L3-10"][1])
    else:
        if TEST not in changed_paths:
            steps.append("Repair tests still match intake. Add regression assertions for the assigned decisions.")
        if not report:
            steps.append("Obtain a public check on the current revision.")
        elif unknown:
            steps.append("Report the execution gap. Inspect diff and submit with limits if further checks are unavailable.")
        if "smoke" in failed:
            steps.append("Trace existing callers and their assertions in tests/test_smoke.py against the changed paths.")
        if "tests" in failed:
            steps.append("Compare tests/test_repair.py setup, return values and durable effects to the assignment.")
        if failed:
            steps.extend(s for _, _, s in work(ticket["task"]))
            steps.append("Change the cause and recheck both suites before handoff.")
        if not steps:
            steps.append("Prepare the exact revision, changes and limitations for independent assessment.")
    return dict(failed=failed, unavailable=unknown if not blocked else [],
                prior_revision=prior["revision"] if prior else None,
                persistent=[k for k in failed if before.get(k) is False],
                regressions=[k for k in failed if before.get(k) is True],
                recovered=[k for k, ok in after.items() if ok is True and before.get(k) is False],
                next=steps, decisions=decisions,
                owner="circulation lead" if blocked else "developer" if failed else "reviewer")


def select(reports, preferred):
    """Compare complete public outcomes on the same suites. Preserve ties and uncertainty."""
    if any(any(v is None for v in r["checks"].values()) for r in reports):
        return None
    wins = [sum(r["checks"].values()) for r in reports]
    return preferred if wins[preferred] == max(wins) else wins.index(max(wins))

