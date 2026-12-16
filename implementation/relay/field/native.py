"""Public native function definitions and strict, revision-bound Relay action decoding.

A call proposes data only. The desk owns ticket scope, authority, source limits and
execution. No participant supplies a revision, a tool result or an assessment.
"""
from copy import deepcopy

from .repository import EDIT, MAX_SOURCE, decode


def _object(fields=None, optional=()):
    fields = fields or {}
    return dict(type="object", properties=fields, required=[k for k in fields if k not in optional],
                additionalProperties=False)


def _array(item):
    return dict(type="array", items=item, minItems=1)


_TEXT = dict(type="string", minLength=1)
_LINE = dict(type="integer", minimum=1)
_FILE = _object(dict(path=_TEXT, source=dict(type="string")))
_PATHS = frozenset((*EDIT, "README.md", "docs/assignment.md", "tests/test_smoke.py",
                    "relay/__init__.py", "relay/__main__.py"))
# Desk capability, function description and argument schema. The decoder checks the same schema.
_SPEC = {
    "list": ("list", "Show the current repository, function names and imports.", _object()),
    "read": ("read", "Read complete files together. Use exact paths from the directory.",
             _object(dict(paths=_array(_TEXT)))),
    "symbol": ("read", "Read one uniquely named definition from a file.",
               _object(dict(path=_TEXT, symbol=_TEXT))),
    "lines": ("read", "Read an inclusive line range, starting at line 1.",
              _object(dict(path=_TEXT, start=_LINE, end=_LINE))),
    "search": ("search", "Search all files for one literal substring, ignoring case.",
               _object(dict(text=_TEXT))),
    "diff": ("diff", "Show changes since the issued revision.", _object()),
    "write_file": ("patch", "Replace one writable file with complete source. Multiple writes to distinct "
                   "paths are atomic. Wait for the result before calling check.",
                   _FILE),
    "check": ("check", "Request public smoke and repair checks on this revision. May follow whole-file reads.",
              _object()),
    "submit": ("submit", "Freeze this revision. Describe changes, evidence, unverified work and limits.",
               _object(dict(handoff=_TEXT))),
    "escalate": ("escalate", "Ask the circulation lead for a binding policy decision and end the session.",
                 _object(dict(question=_TEXT))),
    "stop": ("stop", "End without submitting a draft.", _object()),
    "brief": ("brief", "Assemble task-linked source and obligations.", _object()),
    "plan": ("plan", "Plan work by dependency and identify applicable checks.", _object()),
    "policy": ("policy", "Reconcile the ticket authority and the issued expiry clause.", _object()),
    "impact": ("impact", "Trace callers of selected files or current changes.",
               _object(dict(paths=_array(_TEXT)), optional=("paths",))),
    "reflect": ("reflect", "Review public check results, regressions and open work.", _object()),
    "remember": ("remember", "Save a participant note for this session and revision.",
                 _object(dict(key=dict(type="string", enum=["decision", "plan", "risk", "evidence"]), text=_TEXT))),
    "explore": ("explore", "Compare alternative groups of complete files without changing the draft. "
                "Optional pick is a zero-based preference.",
                _object(dict(options=_array(_object(dict(files=_array(_FILE)))),
                             pick=dict(type="integer", minimum=0)), optional=("pick",))),
}


def definitions(tools):
    """Expand the ordered desk capabilities without granting new permissions."""
    output = []
    for capability in dict.fromkeys(tools):
        matches = [(name, description, schema) for name, (cap, description, schema) in _SPEC.items()
                   if capability == cap]
        if not matches:
            raise ValueError("Unknown desk capability.")
        for name, description, schema in matches:
            output.append(dict(type="function", function=dict(name=name, description=description,
                                                               parameters=deepcopy(schema))))
    return output


def _validate(value, schema, field):
    kind = schema["type"]
    if kind == "object":
        fields = schema["properties"]
        if type(value) is not dict or not set(schema["required"]) <= set(value) <= set(fields):
            expected = ", ".join(schema["required"]) or "none"
            raise ValueError(f"{field} needs an object with only declared fields. Required fields are {expected}.")
        for key, nested in fields.items():
            if key in value:
                _validate(value[key], nested, field + "." + key)
    elif kind == "array":
        if type(value) is not list or not value:
            raise ValueError(f"{field} needs a nonempty array.")
        for item in value:
            _validate(item, schema["items"], field + "[]")
    elif kind == "integer":
        if type(value) is not int or value < schema["minimum"]:
            raise ValueError(f"{field} needs an integer of at least {schema['minimum']}.")
    else:
        if type(value) is not str or "\x00" in value or (schema.get("minLength") and not value.strip()):
            raise ValueError(f"{field} needs valid text.")
        if "enum" in schema and value not in schema["enum"]:
            raise ValueError(f"{field} must be one of {', '.join(schema['enum'])}.")
        if field.endswith((".path", ".paths[]")) and value not in _PATHS:
            raise ValueError(f"{field} must be an exact issued file path.")


def _proposal(files, revision):
    paths = set()
    edits = []
    for item in files:
        path, source = item["path"], item["source"]
        if path in paths:
            raise ValueError("Supply a single complete write for each distinct file in a proposal.")
        if path not in EDIT:
            raise ValueError("Only files in the writable ticket scope can be replaced.")
        if len(source.encode()) > MAX_SOURCE:
            raise ValueError(f"Keep each source within {MAX_SOURCE} UTF-8 bytes.")
        paths.add(path)
        edits.append(dict(path=path, text=source))
    return dict(base=revision, edits=edits)


def decode_calls(calls, revision, tools=None):
    """Admit the complete response before yielding one action. Never apply a valid prefix."""
    if type(calls) is not list or not calls:
        raise ValueError("Send one function call or an allowed batch.")
    if type(revision) is not str or not revision.strip():
        raise ValueError("The desk requires a current revision.")
    allowed = None if tools is None else set(tools)
    seen = set()
    names, arguments = [], []
    for index, call in enumerate(calls, 1):
        if (type(call) is not dict or set(call) != {"id", "type", "function"}
                or call["type"] != "function" or type(call["id"]) is not str
                or not call["id"] or not call["id"].isprintable() or any(c.isspace() for c in call["id"])):
            raise ValueError(f"Call {index} requires a function and a nonempty identifier.")
        if call["id"] in seen:
            raise ValueError("Every call in a batch requires a distinct identifier.")
        seen.add(call["id"])
        fn = call["function"]
        if (type(fn) is not dict or set(fn) != {"name", "arguments"}
                or type(fn.get("name")) is not str or fn["name"] not in _SPEC):
            raise ValueError(f"Call {index} must use a declared function name and arguments.")
        name = fn["name"]
        cap, _, schema = _SPEC[name]
        if allowed is not None and cap not in allowed:
            raise ValueError(f"Call {index} is unavailable. Choose an advertised function.")
        if type(fn["arguments"]) is not str:
            raise ValueError(f"Call {index} needs a JSON argument string.")
        try:
            args = decode(fn["arguments"])
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise ValueError(f"Call {index} needs one valid JSON object with unique keys.") from None
        _validate(args, schema, name)
        names.append(name)
        arguments.append(args)

    if all(name == "write_file" for name in names):
        return dict(action="patch", **_proposal(arguments, revision))
    inspect = len(names) > 1 and names[-1] == "check"
    reads = names[:-1] if inspect else names
    if all(name == "read" for name in reads):
        return dict(action="inspection" if inspect else "read",
                    paths=[p for item in arguments[:len(reads)] for p in item["paths"]])
    if len(names) != 1:
        raise ValueError("Batch only whole-file reads with one optional final check, or write_file calls alone.")
    name, args = names[0], arguments[0]
    if name == "lines" and args["end"] < args["start"]:
        raise ValueError("End line must equal or follow the start line.")
    if name == "explore":
        options = [_proposal(option["files"], revision) for option in args["options"]]
        if args.get("pick", 0) >= len(options):
            raise ValueError("Choose an existing zero-based option index.")
        return dict(action=name, options=options, pick=args.get("pick", 0))
    if name == "submit":
        return dict(action=name, revision=revision, **args)
    if name == "escalate":
        return dict(action=name, to="circulation lead", **args)
    return dict(action=_SPEC[name][0], **args)

