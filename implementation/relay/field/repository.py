"""Content-addressed repository operations. Participants exchange text, never host paths."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import os

ROOT = Path(__file__).resolve().parents[1]
STATES = ROOT / "states"
EDIT = ("relay/queue.py", "relay/notifications.py", "relay/service.py",
        "relay/storage.py", "relay/timeline.py", "tests/test_repair.py")
SCOPE = "relay-tree/1"
MAX_SOURCE = 49152
MAX_TREE = 262144


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def decode(raw):
    def strict(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("Duplicate key")
        return dict(pairs)
    result = json.loads(raw, object_pairs_hook=strict)
    encoded(result)
    return result


def sha(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def fingerprint(root):
    return sha({p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(root.glob("*.py"))})


def engine():
    return fingerprint(ROOT / "field")


def tree_id(tree):
    return sha([SCOPE, tree])


def inventory(folder):
    """Only called on package files under the reviewer's control."""
    out = {}
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Missing package")
    for f in sorted(folder.rglob("*")):
        if f.is_symlink() or (hasattr(f, "is_junction") and f.is_junction()):
            raise ValueError("Linked file in snapshot")
        if f.is_file() and "__pycache__" not in f.parts:
            key = f.relative_to(folder).as_posix()
            if f.suffix not in (".md", ".py") or f.stat().st_size > MAX_SOURCE:
                raise ValueError("Unexpected source")
            out[key] = f.read_bytes().decode("utf8")
    if not out or len(encoded(out)) > MAX_TREE:
        raise ValueError("Invalid package size")
    return out


def pins():
    return decode((ROOT / "revisions.json").read_bytes())


def frozen(name="start"):
    catalog = pins()
    if name not in catalog:
        raise ValueError("Unknown repository")
    tree = inventory(STATES / name)
    if tree_id(tree) != catalog[name]:
        raise ValueError("Packaged revision changed")
    return tree


def changed(old, new):
    return sorted(p for p in old.keys() | new.keys() if old.get(p) != new.get(p))


def validate(tree):
    if not isinstance(tree, dict) or len(encoded(tree)) > MAX_TREE:
        raise ValueError("Tree limit")
    base = frozen()
    if any(p not in EDIT for p in changed(base, tree)) or not base.keys() <= tree.keys():
        raise ValueError("Outside modification scope")
    for text in tree.values():
        if type(text) != str or len(text.encode()) > MAX_SOURCE or "\0" in text:
            raise ValueError("Text only")
    return tree


def patch(tree, proposal, writable=EDIT):
    """Atomic exact-context substitutions or file writes. Reject ambiguous and stale anchors."""
    if not isinstance(proposal, dict) or set(proposal) != {"base", "edits"} or proposal["base"] != tree_id(tree):
        raise ValueError("Patch base is stale")
    edits = proposal["edits"]
    if not isinstance(edits, list) or not 1 <= len(edits) <= 24:
        raise ValueError("Patch size")
    work = dict(tree)
    for edit in edits:
        if not isinstance(edit, dict) or edit.get("path") not in writable or edit["path"] not in EDIT:
            raise ValueError("Write denied")
        key = edit["path"]
        if set(edit) == {"path", "text"}:
            work[key] = edit["text"]
        elif set(edit) == {"path", "before", "after"} and all(type(edit[k]) is str for k in edit):
            text = work.get(key, "")
            if not edit["before"] or text.count(edit["before"]) != 1:
                raise ValueError("Hunk must match exactly once")
            work[key] = text.replace(edit["before"], edit["after"], 1)
        else:
            raise ValueError("Invalid edit")
        if type(work[key]) is not str or len(work[key].encode()) > MAX_SOURCE:
            raise ValueError("File limit")
    if tree == work:
        raise ValueError("Empty change")
    return validate(work)


def changeset(a, b):
    return {"base":tree_id(a), "edits":[{"path":p, "text":b[p]} for p in changed(a,b)]}


def diff(a, b):
    return "".join(line for p in changed(a,b)
                   for line in difflib.unified_diff(a.get(p,"").splitlines(True), b.get(p,"").splitlines(True),
                                                   fromfile="a/"+p if p in a else "/dev/null", tofile="b/"+p))


def materialize(tree, dest):
    validate(tree)
    dest.mkdir(parents=True, exist_ok=False)
    for name, text in tree.items():
        f = dest/name
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("xb") as file:
            file.write(text.encode())
    if inventory(dest) != tree:
        raise ValueError("Materialisation drift")


def record(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(encoded(data)+b"\n")
        f.flush()
        os.fsync(f.fileno())


def graph(tree):
    """Conservative Python import graph in this repository. Never imports candidate code."""
    modules = {p.removesuffix(".py").replace("/",".").removesuffix(".__init__"):p
               for p in tree if p.endswith(".py")}
    edges = {}
    faults = []
    for p in modules.values():
        edges[p] = set()
        try:
            nodes = ast.walk(ast.parse(tree[p], filename=p))
        except (ValueError, SyntaxError, RecursionError, MemoryError):
            faults.append(p)
            continue
        for n in nodes:
            if isinstance(n, ast.Import):
                names = [x.name for x in n.names]
            elif isinstance(n, ast.ImportFrom):
                root = (("relay." if n.level else "") + (n.module or "")).rstrip(".")
                names = [root+"."+x.name if root+"."+x.name in modules else root for x in n.names]
            else:
                continue
            for name in names:
                if name in modules and modules[name] != p:
                    edges[p].add(modules[name])
    return {"imports":{k:sorted(v) for k,v in edges.items()}, "unparsed":faults}


def impact(base, tree, paths):
    before, after = graph(base), graph(tree)
    affected = set(paths)
    while True:
        callers = {p for g in (before,after) for p,refs in g["imports"].items() if affected.intersection(refs)}
        if callers <= affected:
            break
        affected |= callers
    return {"direct":sorted(paths), "affected":sorted(affected),
            "incomplete":sorted(set(before["unparsed"]+after["unparsed"])),
            "recheck":["public tests","independent acceptance","consumer contract"]}
