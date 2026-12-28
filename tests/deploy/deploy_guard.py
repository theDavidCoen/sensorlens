#!/usr/bin/env python3
"""Deploy documentation guard, v9 (WMSE-26; WMSE-25 should adopt it, plan section 8). FULL ORDERED PIN. Stdlib only.

Security property: no line can enter, leave, move or repeat in docs/DEPLOY.md without an explicit allowlist edit, and
the allowlist file (tests/deploy/fixtures/deploy_allowed_lines.txt) is reviewed in the same diff. The guard does not
judge what a line does: that judgement stays with the human and code review of the allowlist diff. It has no list of
command words, no trigger regexes, no path rules and no Markdown parser.

1. Characters. The document and the allowlist files may contain only printable characters, ASCII space (U+0020) and
   LF. Every other whitespace character (c.isspace(), any Zs, Zl, Zp), every control character (Cc, so CR and tab) and
   every format character (Cf) fails, wherever it is. Every line must also be NFKC-stable.
2. Lines. A line is compared after collapsing runs of ASCII spaces to one and stripping leading and trailing ASCII spaces
   (never str.split()). A line left empty is blank. Continuations follow bash exactly (R8-2): a physical line continues
   only when its very last character is an unquoted, unescaped backslash outside a comment (line_scan). The pieces are
   joined with one space and the backslash is KEPT, so the logical line shows every join as a backslash between two spaces, and the layout of a
   continuation is pinned too (re-wrapping, adding or removing a continuation is an allowlist diff). Refused outright,
   whatever the allowlist says: a backslash followed only by spaces (BACKSLASH-BEFORE-TRAILING-SPACE; bash ends the
   command there), any other unquoted backslash that is not the last character of the line (BACKSLASH-NOT-AT-END-OF-LINE;
   no line of the guide needs one), a comment (an unquoted # at the start of a word) whose text ends in a backslash
   (COMMENT-ENDS-IN-BACKSLASH; bash does not continue a comment), and a continuation right after a physical line that
   ends with a quote still open (CONTINUATION-AFTER-OPEN-QUOTE). Runs of unquoted spaces mean the same to bash, so
   this is safe, with exceptions that the guard closes itself, scanning each physical line like bash does: a run of two or
   more ASCII spaces inside quotes (SPACE-RUN-INSIDE-QUOTES), a backslash inside double quotes or inside single quotes when
   not followed by a letter (BACKSLASH-INSIDE-QUOTES) and a continuation whose physical line ends with a quote still open
   (CONTINUATION-WITH-OPEN-QUOTE) are refused, because inside quotes a run is part of the argument and a join would change it.
   A quote that never closes counts to the end of the line. Leading spaces and runs outside quotes are free.
3. Ordered pin. Within each scope, the sequence of non-blank logical lines of the document must equal the sequence of
   the allowlist for that scope exactly: same lines, same order, same multiplicity. The marker lines are part of the
   sequence of the document scope, so a block cannot move. Scopes: the document (outside the two marker blocks) and the
   two blocks (between their markers). So blank lines, leading and trailing ASCII spaces (never after a backslash) and
   runs of spaces outside quotes are the only free edits.
4. The lines between the two marker pairs must equal the canonical lines (hard-coded in the test).
5. lint_file(): the allowlist file itself is linted. This is defence in depth, not a completeness claim: no lint recognises
   every shell write, and the security property is the ordered pin plus mandatory human and code review of every allowlist
   diff. The lint rejects the risky shapes the reviews found and the structural live-overwrite rules, and it demands an
   exact hard-coded line for every entry that mentions the site (<DOCROOT> or <BACKUP_DIR> in any case, obiettivi, /srv/,
   /var/www) and also has a redirection, cd, a variable, a path-qualified binary, a backslash or a file-operation word
   (cp, install, mv, rsync, tee, dd, ln, rm, sed, truncate, touch, chown, chmod, mkdir, tar, curl, wget, unzip, patch, after
   stripping backslashes and quotes): the entry must be one of FILE_OPS[document] (or a canonical block line hard-coded in
   the test), and the FILE_OPS lines must appear in the document scope exactly in that order. Entries that legitimately hit
   a shape rule are listed one by one in the reviewed exceptions file, per document (never a file-operation line), and each
   exception must itself be an entry of the same document.
6. Several documents. The allowlist file has one section per document, [path] and [path#block]. A document's check reads
   only its own sections and ignores the others; lint_headers() checks that every header names a document of the known
   DOCS list that exists, that a block header names a known block of that document, that no header is repeated, and that
   every line is a header, a comment, a blank line or an entry.
"""
import os
import re
import unicodedata

MARK = re.compile(r"^<!-- (deploy-site|deploy-first-install)-(begin|end) -->$")
UPDATER = ["sensorlens_web_server", "sensorlens_update", "sensorlens_cameras_update", "conta-foto"]
PLACEHOLDER = re.compile(r"<[A-Za-z_0-9]+>")
SCOPES = (None, "deploy-site", "deploy-first-install")
DOCS = ["docs/DEPLOY.md", "docs/play-android-app.md"]  # documents that own a section in the allowlist file
BLOCKS = {"docs/DEPLOY.md": ("deploy-site", "deploy-first-install")}


def norm(s):
    """Collapse runs of ASCII spaces, strip ASCII spaces at both ends of the line. Nothing else."""
    return re.sub(" +", " ", s).strip(" ")


def quote_problems(raw):
    """Quote problems of one PHYSICAL line, scanned like bash (single quotes: no escapes; double quotes: backslash escapes).
    Returns a set of codes: "run" (two or more ASCII spaces inside quotes, which norm() would hide), "backslash" (a backslash
    inside double quotes, or inside single quotes when not followed by a letter such as the \n of curl -w, so nothing inside
    quotes is ever escaped or joined by the guard), "open" (a quote still open at the end of the line). A quote that never
    closes counts to the end of the line."""
    out, q, i = set(), "", 0
    while i < len(raw):
        c = raw[i]
        if q:
            if c == q:
                q = ""
            elif c == "\\" and (q == '"' or not raw[i + 1:i + 2].isalpha()):
                out.add("backslash")
                if q == '"':
                    i += 1
            elif c == " " and raw[i + 1:i + 2] == " ":
                out.add("run")
        elif c == "\\":
            i += 1
        elif c in "'\"":
            q = c
        i += 1
    if q:
        out.add("open")
    return out


def is_bad_char(c):
    return c not in " \n" and (c.isspace() or unicodedata.category(c) in ("Zs", "Zl", "Zp", "Cc", "Cf"))


def bad_chars(raw):
    return [c for c in raw if is_bad_char(c)]


def char_problems(text):
    """Problems of a whole file: any whitespace other than ASCII space and LF, control, format, non-NFKC."""
    out = []
    for n, raw in enumerate(text.split("\n"), 1):
        if bad_chars(raw):
            out.append(("CONTROL-FORMAT-OR-NON-ASCII-WHITESPACE", "line %d" % n))
        elif unicodedata.normalize("NFKC", raw) != raw:
            out.append(("NOT-NFKC", "line %d" % n))
    return out


def scopes(lines):
    """(raw, scope, is_marker) per line; a marker line belongs to the document scope."""
    out, cur, prob, seen = [], None, [], {}
    for raw in lines:
        m = MARK.match(norm(raw))
        if m:
            name, kind = m.groups()
            seen[(name, kind)] = seen.get((name, kind), 0) + 1
            if kind == "begin":
                if cur:
                    prob.append("nested-marker:" + name)
                cur = name
            else:
                if cur != name:
                    prob.append("unbalanced-marker:" + name)
                cur = None
            out.append((raw, None, True))
            continue
        out.append((raw, cur, False))
    if cur:
        prob.append("unclosed-marker:" + cur)
    for k, c in seen.items():
        if c != 1:
            prob.append("marker-repeated:%s-%s" % k)
    return out, prob


def line_scan(raw):
    """Bash-like scan of one physical line: (continues, problems). It continues only when the last character is an
    unquoted, unescaped backslash outside a comment."""
    q, i, probs, cont = "", 0, set(), False
    while i < len(raw):
        c = raw[i]
        if q:
            if c == q:
                q = ""
            elif q == '"' and c == "\\":
                i += 1
        elif c == "\\":
            if i == len(raw) - 1:
                cont = True
            elif raw[i + 1:].strip(" ") == "":
                probs.add("space-after-backslash")
            else:
                probs.add("inner-backslash")
            i += 1
        elif c in "'\"":
            q = c
        elif c == "#" and (i == 0 or raw[i - 1] in " ;&|()"):
            if raw.rstrip(" ").endswith("\\"):
                probs.add("comment-backslash")
            break
        i += 1
    return cont, probs


def logical_lines(lines):
    """(scope, joined normalised text, problem) for every non-blank logical line, marker lines included."""
    sc, prob = scopes(lines)
    out, i = [], 0
    while i < len(sc):
        raw, scope, mark = sc[i]
        parts, problem = [raw], ""
        while not mark and line_scan(parts[-1])[0] and i + 1 < len(sc):
            i += 1
            nraw, nscope, nmark = sc[i]
            if nmark or nscope != scope:
                problem = "continuation-across-marker"
                break
            parts.append(nraw)
        joined = " ".join(parts)
        n = norm(joined)
        if n or problem:
            out.append((scope, n, problem))
        i += 1
    return out, prob


def allowlist_problems(text):
    """Problems of an allowlist or exceptions file (same character rule as the document)."""
    return char_problems(text)


def parse_allow(path, prefix="+ "):
    """(sections, problems) of an allowlist or exceptions file: sections maps the header text to its ordered entries."""
    text = open(path, encoding="utf-8", newline="").read()
    p = allowlist_problems(text)
    assert not p, "bad characters in %s: %s" % (path, p[:2])
    sec, a, probs = None, {}, []
    for n, x in enumerate(text.split("\n"), 1):
        if x.startswith("[") and x.endswith("]"):
            sec = x[1:-1]
            if sec in a:
                probs.append(("header repeated", sec))
            a.setdefault(sec, [])
        elif x.startswith(prefix):
            if sec is None:
                probs.append(("entry before any header", "line %d" % n))
            elif not norm(x[len(prefix):]):
                probs.append(("empty entry", "line %d" % n))
            else:
                a[sec].append(norm(x[len(prefix):]))
        elif x.strip(" ") == "" or x.startswith("#"):
            pass
        else:
            probs.append(("unrecognised line", "line %d" % n))
    return a, probs


def load_allow(p, doc):
    """The scopes of ONE document: [doc] is the document scope (None), [doc#block] a block. Other documents are ignored."""
    a, _ = parse_allow(p)
    r = {}
    for k, v in a.items():
        if k == doc:
            r[None] = v
        elif k.startswith(doc + "#"):
            r[k.split("#", 1)[1]] = v
    r.setdefault(None, [])
    return r


def load_exceptions(p):
    """document -> set of its reviewed exceptions (headers [doc] and [doc#block] both count for doc)."""
    a, _ = parse_allow(p)
    r = {}
    for k, v in a.items():
        r.setdefault(k.split("#", 1)[0], set()).update(v)
    return r


def lint_headers(path, root, docs=None):
    """Header and format problems of an allowlist or exceptions file."""
    docs = DOCS if docs is None else docs
    a, probs = parse_allow(path)
    bad = [("LINT:" + r, str(w)) for r, w in probs]
    for h in a:
        doc, hash_, blk = h.partition("#")
        if doc not in docs:
            bad.append(("LINT:header names a document that is not in the known DOCS list", h))
        elif not os.path.isfile(os.path.join(root, doc)):
            bad.append(("LINT:header names a file that does not exist", h))
        elif hash_ and blk not in BLOCKS.get(doc, ()):
            bad.append(("LINT:header names an unknown block", h))
    return bad


def sequences(logical):
    seq = {}
    for scope, n, problem in logical:
        seq.setdefault(scope, []).append(n)
    return seq


def check(path, doc, allow, canon=None):
    text = open(path, encoding="utf-8", newline="").read()
    lines = text.split("\n")
    bad = []
    if doc != "docs/DEPLOY.md" and any(MARK.match(norm(x)) for x in lines):
        bad.append(("MARKER-OUTSIDE-DEPLOY", ""))
    bad += char_problems(text)
    for n, raw in enumerate(lines, 1):
        qp = quote_problems(raw)
        if "run" in qp:
            bad.append(("SPACE-RUN-INSIDE-QUOTES", "line %d" % n))
        if "backslash" in qp:
            bad.append(("BACKSLASH-INSIDE-QUOTES", "line %d" % n))
        if "open" in qp and raw.rstrip(" ").endswith("\\"):
            bad.append(("CONTINUATION-WITH-OPEN-QUOTE", "line %d" % n))
        cont, lp = line_scan(raw)
        if "space-after-backslash" in lp:
            bad.append(("BACKSLASH-BEFORE-TRAILING-SPACE", "line %d" % n))
        if "inner-backslash" in lp:
            bad.append(("BACKSLASH-NOT-AT-END-OF-LINE", "line %d" % n))
        if "comment-backslash" in lp:
            bad.append(("COMMENT-ENDS-IN-BACKSLASH", "line %d" % n))
        if cont and n > 1 and "open" in quote_problems(lines[n - 2]):
            bad.append(("CONTINUATION-AFTER-OPEN-QUOTE", "line %d" % n))
    logical, prob = logical_lines(lines)
    bad += [("MARKER", p) for p in prob]
    for scope, n, problem in logical:
        if problem:
            bad.append((problem.upper(), n[:110]))
    seq = sequences(logical)
    for scope in sorted(set(seq) | set(allow), key=str):
        got, want = seq.get(scope, []), allow.get(scope, [])
        where = (" in " + scope) if scope else ""
        known = set(want)
        extra = [n for n in got if n not in known]
        for n in extra:
            bad.append(("LINE-NOT-ALLOWED" + where, n[:110]))
        if got != want and not extra:
            i = next((k for k in range(min(len(got), len(want))) if got[k] != want[k]), min(len(got), len(want)))
            bad.append(("ORDER-OR-COUNT-MISMATCH" + where, "first difference at line %d of the scope: %s | allowlist: %s" % (
                i + 1, (got[i] if i < len(got) else "<end>")[:60], (want[i] if i < len(want) else "<end>")[:60])))
    if canon:
        for name, exp in canon.items():
            mm = re.search(r"<!-- %s-begin -->\n\s*\x60\x60\x60\w*\n(.*?)\x60\x60\x60\n<!-- %s-end -->" % (name, name), text, re.S)
            if not mm:
                bad.append(("CANON-MISSING", name))
                continue
            if [norm(x) for x in mm.group(1).split("\n") if norm(x)] != exp:
                bad.append(("CANON-DIFFERS", name))
    return bad


def needed(path):
    """The ordered sequences of non-blank logical lines of the document, by scope (builds the allowlist)."""
    lines = open(path, encoding="utf-8", newline="").read().split("\n")
    logical, _ = logical_lines(lines)
    return sequences(logical)


def stale_allowlist(path, allow):
    """Scopes where the allowlist sequence differs from the document sequence (empty list means identical)."""
    need = needed(path)
    return sorted(str(k) for k in set(need) | set(allow) if need.get(k, []) != allow.get(k, []))


# ---------------------------------------------------------------- allowlist content lint
SHAPES = [
    ("glued redirection or <> operator", lambda e: re.search(r"\S[<>]|[<>]\S", re.sub(r"<!--|-->|<<", "", PLACEHOLDER.sub("PH", e))) is not None),
    ("double slash outside a URL", lambda e: re.search(r"(?<!:)//", e) is not None),
    ("-delete", lambda e: re.search(r"(?<![\w-])-delete\b", e) is not None),
    ("-exec or -execdir", lambda e: re.search(r"(?<![\w-])-exec", e) is not None),
    ("sort -o", lambda e: re.search(r"\bsort\b.*\s-[a-zA-Z]*o", e) is not None),
    ("python of any version", lambda e: re.search(r"(?<![\w-])python[0-9.]*(?![\w-])", e) is not None),
    ("dot or source sourcing", lambda e: re.search(r"(?:^|[;&|(]\s*|&&\s*)(?:\.|source)\s+\S", e) is not None),
    ("find, xargs, eval or exec", lambda e: re.search(r"(?<![\w./-])(find|xargs|eval|exec)(?![\w./-])", e) is not None),
    ("shell -c", lambda e: re.search(r"(?<![\w-])(sh|bash|zsh|dash|ksh)\s+-[a-z]*c\b", e) is not None),
    ("command substitution", lambda e: "$(" in e and not e.startswith("STAMP=")),
    ("updater name, --force or --once", lambda e: any(u in e for u in UPDATER) or re.search(r"--force|--once", e) is not None),
    ("site/ path", lambda e: "site/" in e),
    ("rsync", lambda e: re.search(r"(?<![\w./-])rsync(?![\w-])", e) is not None),
]
FILE_OP = re.compile(r"(?<![\w<./-])(cp|install|mv|rsync|tee|dd|ln|rm|sed|truncate|touch|chown|chmod|mkdir|tar|curl|wget|unzip|patch)(?![\w>./=-])")
TARGET = re.compile(r"<(DOCROOT|BACKUP_DIR)>")
# An entry "mentions the site" when it names a placeholder (any case), "obiettivi", /srv/ or /var/www.
MENTION = re.compile(r"<(?:docroot|backup_dir)>|obiettivi|/srv/|/var/www", re.I)
BACKUPS = ['sudo cp -p <DOCROOT>/obiettivi/index.html <DOCROOT>/obiettivi/index.v<prev>.html', 'sudo cp -p <DOCROOT>/obiettivi/sw.js <DOCROOT>/obiettivi/sw.v<prev>.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.webmanifest <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest']
RESTORES = ['sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.html <DOCROOT>/obiettivi/index.html', 'sudo cp -p <DOCROOT>/obiettivi/sw.v0.17.0.js <DOCROOT>/obiettivi/sw.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.v0.17.0.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/index.v0.17.0.html <DOCROOT>/obiettivi/index.html']
# Per document: every file-operation or site-touching command line (it names the site and may write or fetch),  as exact strings, in document order (compared literally; not
# regex-shaped). A new such line is a deliberate edit of this constant; a document without a key has none.
FILE_OPS = {
    "docs/DEPLOY.md": ['sudo install -d -o <SERVICE_USER> -g <SERVICE_USER> <DOCROOT>/obiettivi <CACHE_DIR>', 'sudo chown -R <SERVICE_USER>:<SERVICE_USER> <DOCROOT>/obiettivi', 'sed -e \'s#<SERVICE_USER>#sensorlens#g\' -e \'s#<INSTALL_DIR>#/opt/sensorlens#g\' \\ -e \'s#<DOCROOT>#/srv/sensorlens#g\' -e \'s#<CACHE_DIR>#/var/cache/sensorlens#g\' \\ -e \'s#<BIND_ADDR>#127.0.0.1#g\' -e \'s#<PORT>#8099#g\' "$f" \\ | sudo tee /etc/systemd/system/$(basename "$f") >/dev/null', "curl -s -o /dev/null -w '%{http_code}\\n' http://127.0.0.1:8099/obiettivi/ # 200", 'sudo install -d <BACKUP_DIR>', 'sudo cp -a <DOCROOT>/obiettivi/lenses.json <DOCROOT>/obiettivi/fotocamere.json <DOCROOT>/obiettivi/update-status.json <DOCROOT>/obiettivi/resolving-power.json <BACKUP_DIR>/', 'sudo cp -a <DOCROOT>/obiettivi/lens-img <DOCROOT>/obiettivi/cam-img <BACKUP_DIR>/', 'sudo cp -p <DOCROOT>/obiettivi/index.html <DOCROOT>/obiettivi/index.v<prev>.html', 'sudo cp -p <DOCROOT>/obiettivi/sw.js <DOCROOT>/obiettivi/sw.v<prev>.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.webmanifest <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.v<prev>.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest', 'sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.html <DOCROOT>/obiettivi/index.html', 'sudo cp -a <DOCROOT>/obiettivi/.well-known/assetlinks.json <BACKUP_DIR>/', 'sudo cp -p <DOCROOT>/obiettivi/sw.v0.17.0.js <DOCROOT>/obiettivi/sw.js', 'sudo cp -p <DOCROOT>/obiettivi/manifest.v0.17.0.webmanifest <DOCROOT>/obiettivi/manifest.webmanifest',     'sudo cp -p <DOCROOT>/obiettivi/index.v0.17.0.html <DOCROOT>/obiettivi/index.html'],
    "docs/play-android-app.md": [],
}


def deep_triggers(e):
    """Why an entry that mentions the site may be a write: a redirection, cd, a variable, a path-qualified binary, a backslash,
    or a file-operation word once backslashes and quotes are stripped. Defence in depth, not a completeness claim."""
    bare = PLACEHOLDER.sub("PH", e)
    out = []
    if ">" in bare:
        out.append("redirection")
    if re.search(r"(?<![\w-])cd\s", e):
        out.append("cd")
    if "$" in e or re.search(r"(?<![\w.-])[A-Za-z_][A-Za-z_0-9]*=", e):
        out.append("variable")
    if re.search(r"/(?:usr/)?(?:local/)?s?bin/", e):
        out.append("path-qualified binary")
    if "\\" in e:
        out.append("backslash")
    if FILE_OP.search(e.replace("\\", "").replace("'", "").replace('"', "")):
        out.append("file-operation word")
    return out


def needs_exact(e):
    return bool(MENTION.search(e)) and bool(deep_triggers(e))


def unlisted_file_ops(text, doc, canon_all):
    """Logical lines of a document that need an exact FILE_OPS or canonical line and are neither."""
    logical, _ = logical_lines(text.split("\n"))
    fo = set(FILE_OPS.get(doc, []))
    return [n for _, n, _ in logical if needs_exact(n) and n not in fo and n not in canon_all]


def lint_entries(allow, canon_all, exceptions, doc="docs/DEPLOY.md"):
    """Shape and file-operation rules for the entries of ONE document; allow maps scope -> ordered entries."""
    bad = []
    fo = set(FILE_OPS.get(doc, []))
    for scope, entries in allow.items():
        for e in dict.fromkeys(entries):
            if needs_exact(e) and e not in fo and e not in canon_all:
                bad.append(("LINT:an entry that names the site (<DOCROOT>, <BACKUP_DIR>, obiettivi, /srv/, /var/www) and may write (" + ", ".join(deep_triggers(e)) + ") is not one of the hard-coded FILE_OPS lines of its document", str(scope) + " | " + e[:100]))
            if e in fo and scope is not None:
                bad.append(("LINT:a FILE_OPS line outside the document scope", str(scope) + " | " + e[:100]))
            if e in exceptions:
                continue
            for name, f in SHAPES:
                if f(e) and not (e in canon_all and name in ("rsync", "site/ path", "updater name, --force or --once", "glued redirection or <> operator")):
                    bad.append(("LINT:" + name, str(scope) + " | " + e[:100]))
            if "--ignore-existing" in e and scope != "deploy-first-install":
                bad.append(("LINT:--ignore-existing outside first-install", str(scope) + " | " + e[:100]))
            if re.search(r"--exclude='/(lenses|fotocamere)\.json'", e) and scope != "deploy-site":
                bad.append(("LINT:exclude pair outside deploy-site", str(scope) + " | " + e[:100]))
            if re.search(r"systemctl\s+start", e) and e not in ("sudo systemctl start sensorlens-cameras.service", "sudo systemctl start sensorlens-catalog.service"):
                bad.append(("LINT:systemctl start other than the two recovery lines", str(scope) + " | " + e[:100]))
    found = [e for e in allow.get(None, []) if e in fo]
    if found != FILE_OPS.get(doc, []):
        bad.append(("LINT:the FILE_OPS lines of the document are not exactly the hard-coded lines in the hard-coded order",
                    doc + ": " + str(len(found)) + " of " + str(len(FILE_OPS.get(doc, [])))))
    for e in exceptions:
        if not any(e in v for v in allow.values()):
            bad.append(("LINT:exception is not an entry of the same document", doc + " | " + e[:100]))
    return bad


def lint_allowlist(allow, canon, exceptions, doc="docs/DEPLOY.md"):
    """allow: scope -> ordered list of entries of docs/DEPLOY.md (as load_allow). Returns the violations of its content."""
    bad = []
    for scope in allow:
        if scope not in SCOPES:
            bad.append(("LINT:unknown scope header", str(scope)))
    canon_all = {l for v in canon.values() for l in v}
    bad += lint_entries(allow, canon_all, exceptions, doc)
    for name, exp in canon.items():
        own = allow.get(name, [])
        if [e for e in own if e in set(exp)] != exp:
            bad.append(("LINT:canonical lines missing, repeated or out of order in their block", name))
        for scope, entries in allow.items():
            if scope != name and (set(exp) & set(entries)):
                bad.append(("LINT:canonical line also allowed outside its block", name + " in " + str(scope)))
    return bad


def lint_file(path, root, canon, exceptions, docs=None):
    """The whole allowlist file. exceptions: document -> set of entries (as load_exceptions), each of its own document."""
    docs = DOCS if docs is None else docs
    bad = lint_headers(path, root, docs)
    canon_all = {l for v in canon.values() for l in v}
    for doc in docs:
        allow = load_allow(path, doc)
        ex = exceptions.get(doc, set())
        if doc == "docs/DEPLOY.md":
            bad += lint_allowlist(allow, canon, ex, doc)
        else:
            bad += lint_entries(allow, canon_all, ex, doc)
    for doc in exceptions:
        if doc not in docs:
            bad.append(("LINT:exceptions for a document that is not in DOCS", doc))
    return bad
