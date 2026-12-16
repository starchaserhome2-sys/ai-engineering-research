"""Relay text operations. Never import, compile, write or run the participant's code."""
from collections import defaultdict
from io import StringIO
import tokenize

from .repository import EDIT, MAX_SOURCE, MAX_TREE, encoded, sha


class Invalid(ValueError):
    """Only controlled messages from this exception are safe to show to a participant."""

    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def text(value, *, empty=False):
    if type(value) is not str or "\0" in value or (not empty and not value.strip()):
        raise Invalid("text", "Use plain text without NUL. Required fields cannot be blank.")
    try:
        value.encode()
    except UnicodeError:
        raise Invalid("text", "Use valid UTF-8 text.") from None
    return value


def propose(tree, revision, scope, proposal):
    """Try edits in order on a private copy. Keep the repository's safety envelope."""
    if type(proposal) is not dict or set(proposal) != {"base", "edits"}:
        raise Invalid("patch", "Supply base and edits together.")
    if proposal["base"] != revision:
        raise Invalid("stale", "Use the current revision as base and check anchors against current text.")
    if not scope:
        raise Invalid("authority", "The circulation lead must resolve the hold before any edit.")
    edits = proposal["edits"]
    if type(edits) is not list or not edits:
        raise Invalid("edits", "Provide a nonempty list of file edits.")
    work = dict(tree)
    for i, item in enumerate(edits, 1):
        if type(item) is not dict or type(item.get("path")) is not str:
            raise Invalid("path", f"Edit {i} needs a file path.")
        p = item["path"]
        if p not in scope or p not in EDIT or p not in tree:
            raise Invalid("scope", f"Edit {i} is outside ticket.scope. Use an exact listed path.")
        if set(item) == {"path", "text"}:
            source = text(item["text"], empty=True)
        elif set(item) == {"path", "before", "after"}:
            before = text(item["before"], empty=True)
            after = text(item["after"], empty=True)
            old = work[p]
            at = old.find(before)
            if not before or at == -1:
                raise Invalid("anchor", f"Edit {i} in {p} needs an exact nonempty match including whitespace.")
            if old.find(before, at + 1) != -1:
                raise Invalid("ambiguous", f"Edit {i} in {p} matches more than once. Include surrounding text.")
            source = old[:at] + after + old[at + len(before):]
        else:
            raise Invalid("edit", f"Edit {i} needs path and either text or both before and after.")
        if len(source.encode()) > MAX_SOURCE:
            raise Invalid("size", f"Edit {i} exceeds {MAX_SOURCE} UTF-8 bytes in {p}.")
        work[p] = source
    if len(encoded(work)) > MAX_TREE:
        raise Invalid("size", f"Keep the serialized repository within {MAX_TREE} bytes.")
    if work == tree:
        raise Invalid("unchanged", "These edits leave every file unchanged. Inspect diff or revise the patch.")
    return work


def _imports(words, path, modules):
    """Find ordinary Python imports, including aliases and grouped relative imports."""
    if words[0] == "from" and "import" in words:
        split = words.index("import")
        parent = "".join(words[1:split])
        if parent.startswith(".") and path.startswith("relay/"):
            parent = "relay" + parent
        parent, body = parent.rstrip("."), words[split + 1:]
    elif words[0] == "import":
        parent, body = "", words[1:]
    else:
        return
    for candidate in "".join(" " if w == "as" else w for w in body if w not in "()").split(","):
        name = candidate.partition(" ")[0]
        if name:
            dotted = parent + "." + name if parent else name
            name = dotted if not parent or dotted in modules else parent
            yield modules.get(name, name.partition(".")[0])


def scan(path, source, modules):
    """Token-level index, including incomplete drafts. This is not a syntax check."""
    imports, spans, active = set(), defaultdict(list), []
    words, tokens = [], []
    warning = None
    line = 0

    def close(column, end):
        while active and active[-1][0] >= column:
            _, name, start = active.pop()
            spans[name].append((start, max(start, end)))

    def statement():
        if not words:
            return
        column, start = words[0].start[1], words[0].start[0]
        close(column, start - 1)
        args = [w.string for w in words]
        if args[0] == "async":
            args = args[1:]
        if len(args) >= 2 and args[0] in ("class", "def") and args[1].isidentifier():
            active.append((column, args[1], start))
        if args:
            imports.update(_imports(args, path, modules))
        words.clear()

    try:
        for token in tokenize.generate_tokens(StringIO(source).readline):
            line = token.start[0]
            if token.type in (tokenize.COMMENT, tokenize.NL, tokenize.ENDMARKER, tokenize.ENCODING):
                continue
            if token.type == tokenize.ERRORTOKEN:
                warning = line
            if token.type == tokenize.NEWLINE:
                if words:
                    tokens.append([token.type, ""])
                statement()
            else:
                tokens.append([token.type, token.string])
                if token.type not in (tokenize.INDENT, tokenize.DEDENT):
                    words.append(token)
    except (tokenize.TokenError, SyntaxError, ValueError, OverflowError, RecursionError):
        warning = max(line, 1)
    close(0, len(source.splitlines()))
    files = sorted(p for p in imports if p in modules.values() and p != path)
    info = {"imports": files, "symbols": sorted(spans)}
    if warning:
        info["incomplete_near_line"] = warning
    return info, dict(spans), sorted(imports - set(files)), sha(tokens) if warning is None else None


class Index:
    """One revision. Reuse immutable index rows for unchanged files."""

    def __init__(self, tree, previous=None):
        self.tree = tree
        self.files, self.spans, self.external, self.tokens = {}, {}, {}, {}
        modules = {p[:-3].replace("/", ".").removesuffix(".__init__"): p
                   for p in tree if p.endswith(".py")}
        for p, source in sorted(tree.items()):
            if previous and previous.tree[p] == source:
                for slot in ("files", "spans", "external", "tokens"):
                    before = getattr(previous, slot)
                    if p in before:
                        getattr(self, slot)[p] = before[p]
                continue
            row = {"bytes": len(source.encode()), "lines": len(source.splitlines())}
            if p.endswith(".py"):
                info, self.spans[p], self.external[p], self.tokens[p] = scan(p, source, modules)
                row.update(info)
            self.files[p] = row

    def paths(self, paths):
        if type(paths) is not list or not paths or any(type(p) is not str or p not in self.tree for p in paths):
            raise Invalid("paths", "Use exact repository paths from list, as a nonempty list of strings.")
        return list(dict.fromkeys(paths))

    def read(self, action):
        if set(action) == {"paths"}:
            return {p: (1, self.tree[p]) for p in self.paths(action["paths"])}
        if "path" not in action or not (set(action) <= {"path", "start", "end"} or
                                        set(action) == {"path", "symbol"}):
            raise Invalid("read", "Use paths for whole files or path with optional start/end or symbol.")
        p, = self.paths([action["path"]])
        if set(action) == {"path"}:
            return {p: (1, self.tree[p])}
        lines = self.tree[p].splitlines(keepends=True)
        if "symbol" in action:
            ranges = self.spans.get(p, {}).get(text(action["symbol"]), ())
            if len(ranges) != 1:
                raise Invalid("symbol", "No unique definition. Use list, search and then read the line range.")
            start, end = ranges[0]
        else:
            start, end = action.get("start", 1), action.get("end", len(lines))
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
                raise Invalid("lines", f"Use inclusive line numbers from 1 through {len(lines)} in {p}.")
        return {p: (start, "".join(lines[start - 1:end]))}


class WorkingSet:
    """Track supplied lines for this revision only. Never infer understanding."""

    def __init__(self):
        self.seen = defaultdict(set)

    def invalidate(self, edited):
        for path in edited:
            self.seen.pop(path, None)

    def track(self, rows):
        total = fresh = 0
        for p, start, source in rows:
            for i, line in enumerate(source.splitlines(keepends=True), start):
                size = len(line.encode())
                total += size
                if i not in self.seen[p]:
                    self.seen[p].add(i)
                    fresh += size
        return dict(source_bytes=total, new_source_bytes=fresh, redundant=total > 0 and fresh == 0)

    def deliver(self, found):
        stats = self.track((path, start, s) for path, (start, s) in found.items())
        return dict(sources={path: s for path, (_, s) in found.items()},
                    first_line={path: start for path, (start, _) in found.items()}, **stats)

    def search(self, index, action):
        if "text" not in action or not set(action) <= {"paths", "text"}:
            raise Invalid("search", "Supply literal text and optionally restrict to paths.")
        needle = text(action["text"]).casefold()
        paths = index.paths(action["paths"]) if "paths" in action else sorted(index.tree)
        hits = [(p, i, line) for p in paths
                for i, line in enumerate(index.tree[p].splitlines(keepends=True), 1)
                if needle in line.casefold()]
        matches = {}
        for path, n, line in hits:
            matches.setdefault(path, []).append([n, line])
        result = dict(matches=matches, **self.track(hits))
        if not matches:
            result["hint"] = ("No literal match. Try one identifier or phrase as it appears in the file. "
                              "Regular expressions and lists of separate keywords are not expanded.")
        return result

    def coverage(self, index):
        return {p: "full" if len(lines) == index.files[p]["lines"] else "partial"
                for p, lines in sorted(self.seen.items())}

