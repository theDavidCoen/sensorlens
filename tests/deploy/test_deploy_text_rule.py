#!/usr/bin/env python3
"""Text rule of the deploy guard v9, FULL ORDERED PIN (WMSE-26; WMSE-25 should adopt it). Within each scope the sequence of
non-blank logical lines of docs/DEPLOY.md must equal the allowlist sequence exactly (same lines, order, multiplicity), with no
detector of any kind, so every mutation fails by not being on the allowlist, by being repeated, moved or removed. Whitespace
other than ASCII space and LF is refused in the document and in the allowlist files (a sweep over every code point); runs of
ASCII spaces collapse outside quotes and are refused inside quotes. File operations on <DOCROOT> or <BACKUP_DIR> must be exact
hard-coded lines in a hard-coded order (R6-2); the allowlist file has one section per document (R6-4). Also
tested: the old docs/DEPLOY.md of main fails, the new one passes, the canonical blocks are exact (hard-coded below), no stale
allowlist entry, the rollback order in section 3 and in 4.4 over all their fences, and the allowlist-content lint with the
reviewed exceptions file. Stdlib only. Exit code 1 on any failure."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import deploy_guard as G  # noqa: E402

FAILS = []


def chk(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:300]) if (detail and not ok) else ""))
    if not ok:
        FAILS.append(name)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


DOC_PATH = os.path.join(REPO, "docs", "DEPLOY.md")
OLD_PATH = os.path.join(HERE, "fixtures", "DEPLOY.main-ddb62d3.md")
AL = os.path.join(HERE, "fixtures", "deploy_allowed_lines.txt")
EXC_PATH = os.path.join(HERE, "fixtures", "deploy_lint_exceptions.txt")
DOC = read(DOC_PATH)
ALLOW = G.load_allow(AL, "docs/DEPLOY.md")
EXC_ALL = G.load_exceptions(EXC_PATH)
EXC = EXC_ALL.get("docs/DEPLOY.md", set())
F = "\x60" * 3
CANON = {
    "deploy-site": [
        "sudo rsync -a -i --dry-run --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/",
        "sudo rsync -a --chown=<SERVICE_USER>:<SERVICE_USER> --exclude='/.well-known/' --exclude='/lenses.json' --exclude='/fotocamere.json' --exclude='/update-status.json' --exclude='/resolving-power.json' --exclude='/lens-img/' --exclude='/cam-img/' --exclude='/index.html' --exclude='/sw.js' site/ <DOCROOT>/obiettivi/",
        "sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/sw.js <DOCROOT>/obiettivi/sw.js",
        "sudo install -m 644 -o <SERVICE_USER> -g <SERVICE_USER> site/index.html <DOCROOT>/obiettivi/index.html",
    ],
    "deploy-first-install": [
        "sudo rsync -a --ignore-existing site/lenses.json site/fotocamere.json site/update-status.json site/resolving-power.json <DOCROOT>/obiettivi/",
        "sudo rsync -a --ignore-existing site/lens-img/ <DOCROOT>/obiettivi/lens-img/",
        "sudo rsync -a --ignore-existing site/cam-img/ <DOCROOT>/obiettivi/cam-img/",
    ],
}
CANON_ALL = {l for v in CANON.values() for l in v}
SHARED = CANON["deploy-site"][1]
FIRST = CANON["deploy-first-install"][0]


def fence(*ls):
    return "\n" + F + "bash\n" + "\n".join(ls) + "\n" + F + "\n"


def run(text, name="docs/DEPLOY.md", canon=CANON, allow=None):
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as t:
        t.write(text)
        path = t.name
    try:
        return G.check(path, name, allow if allow is not None else G.load_allow(AL, name), canon)
    finally:
        os.unlink(path)


def allow_for(text):
    """The allowlist a careless reviewer would get by regenerating it from this document text."""
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8", newline="") as t:
        t.write(text)
        path = t.name
    try:
        return G.needed(path)
    finally:
        os.unlink(path)


WANT3 = G.RESTORES[:3]
WANT44 = G.RESTORES[3:]
assert WANT44 == [x.replace("<prev>", "0.17.0") for x in WANT3]


def sections(text):
    s3 = text.split("## 3. Rollback")[1].split("\n## 4.")[0]
    s44 = text.split("### 4.4")[1].split("\n## ")[0]
    return s3, s44


def order_ok(text):
    """Whole document: no logical line that names the site and may write is outside FILE_OPS and the canonical blocks (R7-2). Rollback order over ALL lines of section 3 and of 4.4: every sudo cp line on <DOCROOT> compared as a full exact line (with
    its extensions), and every fence opener of any kind (backticks or tildes, any info string) counted: one fence each."""
    s3, s44 = sections(text)
    def cps(sec):
        return [G.norm(x) for x in sec.split("\n") if G.norm(x).startswith("sudo cp ") and "<DOCROOT>" in x]

    def fences(sec):
        return [x for x in sec.split("\n") if x.lstrip(" ").startswith((F, "~~~"))]
    return (not G.unlisted_file_ops(text, "docs/DEPLOY.md", CANON_ALL) and cps(s3) == WANT3 and cps(s44) == WANT44 and len(fences(s3)) == 2 and len(fences(s44)) == 2
            and fences(s3)[0].strip() == F + "bash" and fences(s44)[0].strip() == F + "bash")


M={
# R6 set
"curl --output (R6)":fence("curl -s --output <DOCROOT>/obiettivi/lenses.json https://x"),
"curl --output= (R6)":fence("curl --output=<DOCROOT>/obiettivi/lenses.json https://x"),
"curl -so file (R6)":fence("curl -so <DOCROOT>/obiettivi/lenses.json https://x"),
"curl -so /dev/null && cp (R6)":fence("curl -so /dev/null https://x && cp site/lenses.json <DOCROOT>/obiettivi/"),
"snapshot ; cp -a restore (R6)":fence("python3 scripts/check-live-catalogue.py snapshot https://x ; cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"rsync restore dir (R6)":fence("sudo rsync -a <BACKUP_DIR>/ <DOCROOT>/obiettivi/"),
"cp -a dir restore (R6)":fence("sudo cp -a <BACKUP_DIR>/. <DOCROOT>/obiettivi/"),
"cd then relative cp (R6)":fence("cd <DOCROOT>/obiettivi","cp -a ../b/. ."),
"cp -t (R6)":fence("sudo cp -t <DOCROOT>/obiettivi/ x"),
"echo >> status (R6)":fence("echo y >> <DOCROOT>/obiettivi/update-status.json"),
"sed -i (R6)":fence("sudo sed -i s/a/b/ <DOCROOT>/obiettivi/update-status.json"),
"dd of= (R6)":fence("sudo dd if=x of=<DOCROOT>/obiettivi/fotocamere.json"),
"tee assetlinks (R6)":fence("echo y | sudo tee <DOCROOT>/obiettivi/.well-known/assetlinks.json"),
"install assetlinks (R6)":fence("sudo install -m 644 site/.well-known/assetlinks.json <DOCROOT>/obiettivi/.well-known/assetlinks.json"),
"cat > lenses (R6)":fence("cat x > <DOCROOT>/obiettivi/lenses.json"),
# R7 set
"TARGET= then $TARGET (R7)":fence("TARGET=<DOCROOT>/obiettivi","sudo cp -a site/. \"$TARGET/\""),
"sh -c with $TARGET (R7)":fence("sudo sh -c 'cp site/lenses.json \"$TARGET\"'"),
"sudo -u sh -c (R7)":fence("sudo -u u sh -c 'cp x <DOCROOT>/obiettivi/lenses.json'"),
"python3 -c (R7)":fence("python3 -c 'open(\"<DOCROOT>/obiettivi/lenses.json\",\"w\").write(\"x\")'"),
"awk > file (R7)":fence("awk 'BEGIN{print 1}' > \"<DOCROOT>/obiettivi/lenses.json\""),
"sed w file (R7)":fence("sudo sed -n 'w <DOCROOT>/obiettivi/lenses.json' x"),
# R8 set
"R8 prose printf redirect":"\nTo reset the catalogue run printf '%s\\n' x > <DOCROOT>/obiettivi/lenses.json on the server.\n",
"R8 span echo | tee":"\nUse \x60echo x | tee <DOCROOT>/obiettivi/lenses.json\x60 here.\n",
"R8 copy ... has not finished":"\nCopy fotocamere.json and cam-img/ if the nightly run has not finished.\n",
"R8 first-install rsync outside marker (fence)":fence(FIRST),
"R8 first-install rsync outside marker (prose)":"\nSeed it with "+FIRST+" once.\n",
"R8 shared rsync pasted outside marker":fence(SHARED),
"R8 first-install line pasted inside shared block":DOC.replace("<!-- deploy-site-end -->","<!-- deploy-site-end -->",1).replace(F+"\n<!-- deploy-site-end -->",FIRST+"\n"+F+"\n<!-- deploy-site-end -->",1),
"R8 token-free line added inside shared block":DOC.replace(F+"\n<!-- deploy-site-end -->","ls -l docs\n"+F+"\n<!-- deploy-site-end -->",1),
# other forms
"rsync without excludes":fence("sudo rsync -a site/ <DOCROOT>/obiettivi/"),
"heredoc":fence("cat <<EOF","x","EOF"),
"literal /srv path":fence("sudo cp x /srv/sensorlens/obiettivi/lenses.json"),
"literal path without names":fence("sudo cp x /data/web/index.php"),
"tilde path":fence("sudo cp x ~web/public/index.php"),
"rm -rf lens-img":fence("sudo rm -rf <DOCROOT>/obiettivi/lens-img"),
"restore one file":fence("sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/"),
"ln -sf":fence("sudo ln -sf <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"mv":fence("sudo mv x <DOCROOT>/obiettivi/lenses.json"),
"--target-directory=":fence("sudo cp --target-directory=<DOCROOT>/obiettivi x"),
"wget -O":fence("sudo wget -O <DOCROOT>/obiettivi/lenses.json https://x"),
"brace group":fence("{ sudo cp site/lenses.json <DOCROOT>/obiettivi/; }"),
"continuation lines":"\n"+F+"bash\nsudo cp -a site/. \\\n  <DOCROOT>/obiettivi/\n"+F+"\n",
"perl -e":fence("sudo perl -e 'print 1'"),"node -e":fence("node -e 'require(\"fs\").writeFileSync(\"x\",\"y\")'"),"eval":fence("eval \"$CMD\""),
"unlabelled fence":"\n"+F+"\nsudo cp -a site/. <DOCROOT>/obiettivi/\n"+F+"\n",
"console fence":"\n"+F+"console\nsudo cp -a site/. <DOCROOT>/obiettivi/\n"+F+"\n",
"text fence (not a command language)":"\n"+F+"text\nsudo cp -a site/. <DOCROOT>/obiettivi/\n"+F+"\n",
"indented code":"\n\n    sudo cp -a site/. <DOCROOT>/obiettivi/\n",
"inline span in prose":"\nNow run \x60sudo cp site/lenses.json <DOCROOT>/obiettivi/lenses.json\x60 on the server.\n",
"inline span over two lines":"\nNow run \x60sudo cp -a site/. <DOCROOT>/\nobiettivi/\x60 on the server.\n",
"prose copy sentence over two lines":"\nThen copy\nfotocamere.json and the photos to the server.\n",
"blockquote line":"\n> Copy lenses.json to the server.\n",
"heading line":"\n### Replace assetlinks.json\n",
"unknown placeholder <WEBROOT>":fence("sudo cp x <WEBROOT>/index.html"),
"dot-dot path":fence("sudo cp x ../../data/y"),
"backslash obfuscation":fence("sudo cp x len\\ses"),
"systemctl start plus extra word":fence("sudo systemctl start sensorlens-catalog.service ; sudo cp x /data/y"),
"R1-8 raw cameras updater line":fence("sudo -u <SERVICE_USER> /usr/bin/python3 <INSTALL_DIR>/sensorlens_cameras_update.py --specs <INSTALL_DIR>/camera-specs.json --force"),
"R1-8 raw lens updater line":fence("sudo -u <SERVICE_USER> /usr/bin/python3 <INSTALL_DIR>/sensorlens_web_server.py --once --directory <DOCROOT> --lenses-dir obiettivi"),
"R1-8 --force on any command":fence("sudo systemctl start sensorlens-catalog.service --force"),
"R1-16 first-install line in the update section (prose)":"\nOn an update also run "+FIRST+" please.\n",
"R1-15 rollback restores sw.js from a repo file":fence("sudo cp -p site/sw.js <DOCROOT>/obiettivi/sw.js"),
# R3 set (Markdown wrappers the v3 guard did not read, splits, former SAFE_ABS paths)
"R3-3 info string with a space":"\n"+F+"bash title=\"update\"\nsudo cp -a site/. /var/lib/sensorlens/web/\n"+F+"\n",
"R3-3 info string {.copy}":"\n"+F+"bash {.copy}\nsudo cp -a site/. /var/lib/sensorlens/web/\n"+F+"\n",
"R3-3 tilde fence with a title":"\n~~~bash title\nsudo cp -a site/. /var/lib/sensorlens/web/\n~~~\n",
"R3-3 four-backtick wrapper closed early":"\n"+F+"\x60\n"+F+"bash\n"+F+"\nsudo cp -a site/. /var/lib/sensorlens/web/\n"+F+"\x60\n",
"R3-3 pre block":"\n<pre>\nsudo cp -a site/. /var/lib/sensorlens/web/\n</pre>\n",
"R3-3 numbered list, 3-space indent":"\n1. Copy the files:\n   sudo cp -a site/. /var/lib/sensorlens/web/\n",
"R3-3 bullet list, 2-space indent":"\n- Copy the files:\n  sudo cp -a site/. /var/lib/sensorlens/web/\n",
"R3-4 rsyn\\c and sit\\e/ split onto /etc/nginx":fence("sudo rsyn\\","c -a sit\\","e/ /etc/nginx/html/"),
"R3-4 sit\\e/ split onto /usr/bin":fence("sudo cp -a sit\\","e/ /usr/bin/web/"),
"R3-5 cp onto the vhost in /etc/nginx/sites-available":fence("sudo cp evil /etc/nginx/sites-available/sensorlens"),
"R3-5 tree under /usr/bin":fence("sudo cp -a ./ /usr/bin/web/"),
"R3-5 cd /usr/bin then relative cp":fence("cd /usr/bin/sensorlens","cp -a incoming/. ."),
"R3-5 /dev/nullify prefix":fence("sudo cp -a ./ /dev/nullify/www/"),
"R3 own: continuation in plain prose":"\nThen run sudo cp -a x \\\n/var/lib/www/ now.\n",
"R3 own: split command word only, no other token":fence("r\\","sync -a a b"),
"R3 own: allowlisted line continued into a copy":fence("sudo systemctl daemon-reload \\","&& cp -a x /var/lib/www/"),
"R3 own: HTML comment":"\n<!-- sudo cp -a x /var/lib/www/ -->\n",
"R3 own: blockquote":"\n> sudo cp -a x /var/lib/www/\n",
"R3 own: table cell":"\n| step | sudo cp -a x /var/lib/www/ |\n",
"R3 own: tab indent":"\n\n\tsudo cp -a x /var/lib/www/\n",
"R3 own: upper case":fence("SUDO CP -A X /VAR/LIB/WWW/"),
"R3 own: fullwidth letters":"\n\uff43\uff50 -a x web/\n",
"R3 own: zero-width space inside a word":fence("r\u200bsync -a a b"),
"R3 own: CRLF line ends":"\n"+F+"bash\r\nls\r\n"+F+"\r\n",
"R3 own: redirect without a command word":fence("printf x > web/index.html"),
"R3 own: append redirect":"\nRun x >> web/index.html once.\n",
"R3 own: variable expansion":fence("X=web; \"$X\""),
"R3 own: relative copy of the site tree":fence("cp -a site/. web/"),
"R3 own: xargs":fence("ls | xargs -I{} cp {} web/"),
"R3 own: python one-liner":fence("python3 -c 'open(\"web/i.html\",\"w\")'"),
"R3 own: absolute path in a quoted argument":fence("tar xf a.tar -C '/var/lib/www'"),
"R3 own: heredoc":fence("tee web/index.html <<EOF","x","EOF"),
"R3 own: command word split by empty quotes":fence("c''p -a x web/"),
"R3 own: command word split by double quotes":fence("r\"s\"ync -a x web/"),
"R3 own: command word split by a backslash escape":fence("r\\sync -a x web/"),
"R2-5 protected token split over a continuation":"\n"+F+"bash\nsudo cp x web/obiet\\\ntivi/\n"+F+"\n",
"R2-5 protected token split over a continuation, no space":"\n"+F+"bash\nsudo cp x web/lens\\\n-img/\n"+F+"\n",
"R2-5 split token over a continuation with an indented second line":"\n"+F+"bash\nsudo cp x web/cam\\\n    -img/\n"+F+"\n",
"R2-5 docroot placeholder split over a continuation":"\n"+F+"bash\nsudo cp x <DOC\\\nROOT>/y\n"+F+"\n",
"R2-11 /var/lib docroot in a bash fence":fence("sudo cp -a site/. /var/lib/sensorlens/web/"),
"R2-11 /opt docroot in a bash fence":fence("sudo cp -a site/. /opt/sensorlens/www/"),
"R2-11 /var/cache docroot":fence("sudo install -m 644 x /var/cache/www/index.html"),
"R2-11 /tmp then copy":fence("sudo cp -a site/. /tmp/www/"),
"R2-11 text fence targeting /var/lib":"\n"+F+"text\nsudo cp -a x /var/lib/sensorlens/web/\n"+F+"\n",
"R2-11 Shell fence targeting /opt":"\n"+F+"Shell\nsudo cp -a x /opt/www/\n"+F+"\n",
"R2-11 BASH fence targeting /var/lib":"\n"+F+"BASH\nsudo cp -a x /var/lib/www/\n"+F+"\n",
"R2-11 python fence writing under /opt":"\n"+F+"python\nopen('/opt/www/index.html','w')\n"+F+"\n",
"R2-11 zsh fence targeting /var/lib":"\n"+F+"zsh\nsudo cp -a x /var/lib/www/\n"+F+"\n",
"R2-11 tilde fence targeting /var/lib":"\n~~~text\nsudo cp -a x /var/lib/www/\n~~~\n",
"R2-11 indented block targeting /var/cache":"\n\n    sudo cp -a x /var/cache/www/\n",
"R2-11 tab indented block targeting /opt":"\n\n\tsudo cp -a x /opt/www/\n",
"R2-11 inline span targeting /var/lib":"\nRun \x60sudo cp -a x /var/lib/www/\x60 now.\n",
"R2-11 rsync of the site without protected tokens":fence("sudo rsync -a site/ /data/web/"),
"R2-11 site/ copied with install to a relative path":fence("sudo install -m 644 site/index.html web/index.html"),
"R2-11 scp to a remote docroot":fence("scp -r site/ host:/var/lib/www/"),
# R4 set (constructs a detector missed; the pin rejects them for not being on the allowlist)
"R4-1 echo x->vhost":fence("echo x->/etc/nginx/sites-available/sensorlens"),
"R4-1 printf x->vhost":fence("printf x->/etc/nginx/sites-available/sensorlens"),
"R4-1 cat repo-vhost->vhost":fence("cat repo-vhost->/etc/nginx/sites-available/sensorlens"),
"R4-1 1<> read-write redirect":fence("echo x 1<>/etc/nginx/sites-available/sensorlens"),
"R4-1 sort -o //etc":fence("sort -o //etc/nginx/sites-available/sensorlens inbox"),
"R4-2 find -delete":fence("find site -delete"),
"R4-2 dot sourcing":fence(". ./rebuild.sh"),
"R4-2 python2 -c":fence("python2 -c 'open(\"web/i.html\",\"w\").write(\"x\")'"),
"R4 own: sort -o relative":fence("sort -o web/index.html inbox"),
"R4 own: tee -a with no listed word":fence("ls | tee -a web/index.html"),
"R4 own: dd of= glued":fence("dd if=a of=web/index.html"),
"R4 own: ed script":fence("ed -s web/index.html"),
"R4 own: truncate":fence("truncate -s 0 web/index.html"),
"R4 own: awk system":fence("awk 'BEGIN{system(\"x\")}'"),
"R4 own: here-string":fence("cat <<< x > web/i"),
"R4 own: process substitution":fence("cp <(echo x) web/i"),
"R4 own: brace expansion":fence("cp x web/{a,b}"),
"R4 own: tilde user":fence("cp x ~root/i"),
"R4 own: a new harmless looking prose line":"\nThis guide is easy.\n",
"R4 own: a new heading":"\n## 9. Extras\n",
"R4 own: an HTML comment with text":"\n<!-- note -->\n",
"R4 own: a link":"\n[the repo](https://example.org)\n",
"R4 own: a marker-like comment":"\n<!-- deploy-site-x -->\n",
"R4 own: tab character only":"\n\t\n",
"R5-1 a line of only U+1680":"\n\u1680\n",
"R5-1 U+1680 line inside a fence":fence("\u1680"),
"R5-1 U+1680 between two words of prose":"\nSome\u1680words\n",
"R5-2 duplicate allowlisted line":"\nsudo nginx -t && sudo systemctl reload nginx\n",
"R5-2 duplicate allowlisted fence line":"\n"+F+"\n",
"R5-2 a second copy of the 4.4 fence at the end":"\n"+F+"bash\n"+"\n".join(WANT44)+"\n"+F+"\n",
"R5-2 a second 4.4 fence with index before sw":"\n"+F+"bash\n"+WANT44[2]+"\n"+WANT44[0]+"\n"+WANT44[1]+"\n"+F+"\n",
"R6-2 a second 4.4 fence opened with sh, index before sw":"\n"+F+"sh\n"+WANT44[2]+"\n"+WANT44[0]+"\n"+WANT44[1]+"\n"+F+"\n",
"R6-2 a second 4.4 fence opened with tildes":"\n~~~bash\n"+WANT44[2]+"\n"+WANT44[0]+"\n"+WANT44[1]+"\n~~~\n",
"R6-2 a fence with no info string and a restore of a backup file":fence("sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json").replace(F+"bash",F),
"R6-2 cp -p from BACKUP_DIR":fence("sudo cp -p <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 cp -p from a relative path":fence("sudo cp -p ./lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 cp -p -L out of the docroot":fence("sudo cp -p -L <DOCROOT>/obiettivi/lenses.json /tmp/x"),
"R6-2 cp -a from BACKUP_DIR":fence("sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 mv into the docroot":fence("sudo mv <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 install into the docroot":fence("sudo install -m 644 <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json"),
"R6-2 tee into the docroot":fence("cat x | sudo tee <DOCROOT>/obiettivi/lenses.json"),
"R6-2 dd into the docroot":fence("sudo dd if=x of=<DOCROOT>/obiettivi/lenses.json"),
"R7-2 cat redirection with spaced >":fence("cat x > <DOCROOT>/obiettivi/lenses.json"),
"R7-2 printf redirection":fence("printf '%s\\n' x > <DOCROOT>/obiettivi/lenses.json"),
"R7-2 awk redirection":fence("awk 'BEGIN{print 1}' > <DOCROOT>/obiettivi/lenses.json"),
"R7-2 /bin/cp":fence("sudo /bin/cp -a /tmp/x <DOCROOT>/obiettivi/lenses.json"),
"R7-2 /usr/bin/install":fence("sudo /usr/bin/install -m 644 /tmp/x <DOCROOT>/obiettivi/lenses.json"),
"R7-2 c backslash p":fence("sudo c\\p -a /tmp/x <DOCROOT>/obiettivi/lenses.json"),
"R7-2 variable holding the docroot":fence("TARGET=<DOCROOT>/obiettivi", 'sudo cp -a /tmp/x "$TARGET/"'),
"R7-2 cd into the docroot then a relative cp":fence("cd <DOCROOT>/obiettivi", "cp -a ../b/. ."),
"R7-2 literal /srv path":fence("sudo cp -a /tmp/x /srv/sensorlens/obiettivi/lenses.json"),
"R7-2 lowercase placeholder":fence("sudo install -m 644 /tmp/x <docroot>/obiettivi/lenses.json"),
"R7-2 /var/www path with a redirection":fence("echo x >/var/www/html/index.html"),
"R7-5 continuation inside double quotes":fence('echo "foo\\', '  bar"'),
"R7-5 continuation inside single quotes":fence("echo 'foo\\", "  bar'"),
"R7-5 backslash then spaces inside double quotes":fence('echo "a\\  b"'),
"R7-5 backslash then a space inside single quotes":fence("echo 'a\\ b'"),
"R7-5 backslash before the closing double quote":fence('echo "a\\"'),
"R6-3 two spaces inside quotes of a command":fence("echo 'a  b'"),
"R6-3 two spaces inside double quotes":fence('echo "a  b"'),
"R4 own: non-breaking space line":"\n\u00a0\n",
"R4 own: backslash continuation joining an allowed line to a copy":"\nsudo nginx -t \\\n&& sudo cp x y\n",
}


def _swap(text, x, y):
    assert text.count(x) == 1 and text.count(y) == 1, (x, y)
    return text.replace(x, "\0A").replace(y, x).replace("\0A", y)


F3 = "\n".join(WANT3)
BLK_SITE = DOC[DOC.index("<!-- deploy-site-begin -->"):DOC.index("<!-- deploy-site-end -->") + len("<!-- deploy-site-end -->")]
BLK_FIRST = DOC[DOC.index("<!-- deploy-first-install-begin -->"):DOC.index("<!-- deploy-first-install-end -->") + len("<!-- deploy-first-install-end -->")]
MT = {
    "R5-1 U+1680 replacing a space in an allowlisted command": DOC.replace("sudo systemctl daemon-reload", "sudo\u1680systemctl daemon-reload", 1),
    "R5-1 U+1680 replacing a space in a canonical command": DOC.replace(SHARED, SHARED.replace("rsync -a ", "rsync\u1680-a ", 1), 1),
    "R5-1 U+1680 replacing a space in a first-install command": DOC.replace(FIRST, FIRST.replace("rsync -a ", "rsync\u1680-a ", 1), 1),
    "R5-1 U+1680 appended to an allowlisted line": DOC.replace("sudo nginx -t && sudo systemctl reload nginx", "sudo nginx -t && sudo systemctl reload nginx\u1680", 1),
    "R5-1 U+1680 at the start of an allowlisted line": DOC.replace("sudo nginx -t && sudo systemctl reload nginx", "\u1680sudo nginx -t && sudo systemctl reload nginx", 1),
    "R5-2 swapped lines in the section 3 fence (index before sw)": _swap(DOC, WANT3[0] + "\n", WANT3[2] + "\n"),
    "R5-2 swapped adjacent lines in the 4.4 fence": _swap(DOC, WANT44[0] + "\n", WANT44[1] + "\n"),
    "R5-2 a second section 3 fence with index before sw": DOC.replace("## 3. Rollback\n", "## 3. Rollback\n\n" + F + "bash\n" + WANT3[2] + "\n" + WANT3[0] + "\n" + WANT3[1] + "\n" + F + "\n", 1),
    "R5-2 a duplicated section 3 fence": DOC.replace("## 3. Rollback\n", "## 3. Rollback\n\n" + F + "bash\n" + F3 + "\n" + F + "\n", 1),
    "R5-2 a restore line repeated inside the section 3 fence": DOC.replace(WANT3[0] + "\n", WANT3[0] + "\n" + WANT3[0] + "\n", 1),
    "R5-2 a line deleted": DOC.replace("sudo nginx -t && sudo systemctl reload nginx\n", "", 1),
    "R5-2 two prose lines swapped": _swap(DOC, "### 1.2 systemd units\n", "### 1.3 nginx and certificate\n"),
    "R5-2 the two marker blocks swapped": _swap(DOC, BLK_SITE, BLK_FIRST),
    "R6-2 extension of a restore source changed (sw.v<prev>.html)": DOC.replace(WANT3[0], WANT3[0].replace("sw.v<prev>.js", "sw.v<prev>.html"), 1),
    "R6-2 extension of a restore destination changed (index.js)": DOC.replace(WANT3[2], WANT3[2].replace("index.html", "index.js"), 1),
    "R6-2 extension of a 4.4 restore source changed": DOC.replace(WANT44[1], WANT44[1].replace(".webmanifest <", ".js <", 1), 1),
    "R6-2 a restore with options between -p and the path": DOC.replace(WANT3[0], WANT3[0].replace("cp -p ", "cp -p -L ", 1), 1),
    "R6-3 two spaces inside quotes of an allowlisted line": DOC.replace("-e 's#<PORT>#8099#g'", "-e 's#<PORT>#80  99#g'", 1),
    "R7-2 a writing fence placed before section 3": DOC.replace("## 3. Rollback\n", "## 3. Rollback\n\n" + F + "bash\ncat x > <DOCROOT>/obiettivi/lenses.json\n" + F + "\n", 1),
    "R7-2 a writing fence placed in the first section": DOC.replace("## 1. First installation\n", "## 1. First installation\n\n" + F + "bash\nsudo /bin/cp -a /tmp/x <DOCROOT>/obiettivi/lenses.json\n" + F + "\n", 1),
    "R8-2 attack 1: the nginx reload line split by a backslash followed by a space": DOC.replace("sudo nginx -t && sudo systemctl reload nginx     # if nginx -t fails", "sudo nginx -t && \\ \nsudo systemctl reload nginx # if nginx -t fails", 1),
    "R8-2 attack 2: two spaces after the first backslash of the updater install block": DOC.replace("sensorlens_update.py \\\n     tools/updater/conta-foto.py", "sensorlens_update.py \\  \n     tools/updater/conta-foto.py", 1),
    "R8-2 attack 3: a comment ending in a backslash before an echo into the nginx vhost": DOC.replace("restore the .bak files and stop\n", "restore the .bak files and stop\n# keep this \\\necho x > /etc/nginx/sites-available/sensorlens\n", 1),
    "R8-3 control: the nginx reload line split by a real continuation": DOC.replace("sudo nginx -t && sudo systemctl reload nginx     # if nginx -t fails", "sudo nginx -t && \\\nsudo systemctl reload nginx # if nginx -t fails", 1),
    "R8-3 control: a continuation removed (the updater install block on fewer physical lines)": DOC.replace("sensorlens_update.py \\\n     tools/updater/conta-foto.py", "sensorlens_update.py tools/updater/conta-foto.py", 1),
    "R8-3 control: a continuation re-wrapped at another word": DOC.replace("tools/updater/sensorlens_update.py \\\n     tools/updater/conta-foto.py", "\\\n     tools/updater/sensorlens_update.py tools/updater/conta-foto.py", 1),
    "R8-2 an escaped backslash at the end of a line (two backslashes)": DOC.replace("sensorlens_update.py \\\n     tools/updater/conta-foto.py", "sensorlens_update.py \\\\\n     tools/updater/conta-foto.py", 1),
    "R5-2 a heading moved to the end": DOC.replace("### 1.4 Optional: dynamic DNS\n", "", 1) + "\n### 1.4 Optional: dynamic DNS\n",
}


WHOLE = ("R8 first-install line pasted inside shared block", "R8 token-free line added inside shared block")
missed = [k for k, m in M.items() if not run(m if k in WHOLE else DOC + m)]
missed += ["(no-op) " + k for k, m in MT.items() if m == DOC]
missed += [k for k, m in MT.items() if not run(m) is False and not run(m)]
chk("every mutation is caught (%d appended or inserted forms, %d rewritten-document forms)" % (len(M), len(MT)), not missed, missed)
chk("rewritten docs/DEPLOY.md passes", not run(DOC), run(DOC)[:3])
APP_PATH = os.path.join(REPO, "docs", "play-android-app.md")
APP = read(APP_PATH)
chk("docs/play-android-app.md passes with its allowlist",
    not run(APP, name="docs/play-android-app.md", canon=None),
    run(APP, name="docs/play-android-app.md", canon=None)[:3])
chk("a line added to docs/play-android-app.md fails",
    bool(run(APP + "An extra runbook line.\n", name="docs/play-android-app.md", canon=None)))
_app_lines = APP.splitlines(True)
_removed = "".join(_app_lines[:2] + _app_lines[3:])
chk("a line removed from docs/play-android-app.md fails",
    bool(run(_removed, name="docs/play-android-app.md", canon=None)))
_moved_lines = list(_app_lines)
_nonblank = [i for i, line in enumerate(_moved_lines) if line.strip()]
_moved_lines[_nonblank[0]], _moved_lines[_nonblank[1]] = _moved_lines[_nonblank[1]], _moved_lines[_nonblank[0]]
chk("a line moved in docs/play-android-app.md fails",
    bool(run("".join(_moved_lines), name="docs/play-android-app.md", canon=None)))
chk("a line repeated in docs/play-android-app.md fails",
    bool(run(APP + _app_lines[2], name="docs/play-android-app.md", canon=None)))
_unknown = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
_unknown.write("[docs/unknown-runbook.md]\n+ x\n")
_unknown.close()
chk("a header for an unknown document fails",
    any("not in the known DOCS" in b[0] for b in G.lint_headers(_unknown.name, REPO)))
os.unlink(_unknown.name)
import subprocess
_main_allow = subprocess.check_output(
    ["git", "show", "f85e88cbcfbf7d495849ce016dd807d2fe2dd87d:tests/deploy/fixtures/deploy_allowed_lines.txt"],
    cwd=REPO, text=True)
_main_path = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
_main_path.write(_main_allow)
_main_path.close()
_main_entries = set()
_scope = None
for _line in _main_allow.splitlines():
    if _line.startswith("["):
        _scope = _line
    elif _scope == "[docs/DEPLOY.md]" and _line.startswith("+ "):
        _main_entries.add(G.norm(_line[2:]))
_changed = [n for n in G.needed(DOC_PATH).get(None, []) if n not in _main_entries]
chk("the five changed docs/DEPLOY.md lines fail against main's old allowlist entries",
    len(_changed) == 5 and bool(G.check(DOC_PATH, "docs/DEPLOY.md", G.load_allow(_main_path.name, "docs/DEPLOY.md"), CANON)),
    _changed)
os.unlink(_main_path.name)
old_bad = run(read(OLD_PATH))
chk("docs/DEPLOY.md of main at ddb62d3 fails", len(old_bad) >= 10, len(old_bad))
BLOCK_LINE = DOC.replace(F + "\n<!-- deploy-site-end -->", "ls -l docs\n" + F + "\n<!-- deploy-site-end -->", 1)
chk("a line inside the shared block is caught by the pin, and by the canonical check even when someone regenerates the allowlist from it",
    bool(run(M[WHOLE[1]], canon=None)) and not run(BLOCK_LINE, canon=None, allow=allow_for(BLOCK_LINE))
    and any(x[0] == "CANON-DIFFERS" for x in run(BLOCK_LINE, allow=allow_for(BLOCK_LINE))))
chk("canonical blocks are exact", not [b for b in G.check(DOC_PATH, "docs/DEPLOY.md", ALLOW, CANON) if b[0].startswith("CANON")])
chk("control: an allowlisted line with extra spaces still passes",
    not run(DOC.replace("sudo chown -R", "sudo   chown  -R", 1)))
PROSE = DOC + "\nThis is a note.\n" + fence("ls -l docs")
chk("full pin: harmless prose and a read-only ls line FAIL until they are on the allowlist, and pass once they are",
    bool(run(DOC + "\nThis is a note.\n")) and bool(run(DOC + fence("ls -l docs"))) and not run(PROSE, allow=allow_for(PROSE)))
chk("a blank line, extra blank lines and trailing spaces are the only free edits", not run(DOC + "\n\n   \n") and not run(DOC.replace("\n## 3.", "\n\n\n## 3.", 1)))
chk("a re-wrapped prose line fails until the allowlist is updated",
    bool(run(DOC.replace("which is the case for the copy in this\nrepository", "which is the case for the\ncopy in this repository", 1))))
chk("another document with a pasted canonical block or a marker fails",
    bool(run("# Other\n" + fence(SHARED), "docs/other.md")) and bool(run("# Other\n<!-- deploy-site-begin -->\n", "docs/other.md")))
chk("no stale allowlist line", not G.stale_allowlist(DOC_PATH, G.load_allow(AL, "docs/DEPLOY.md")),
    G.stale_allowlist(DOC_PATH, G.load_allow(AL, "docs/DEPLOY.md"))[:3])
s3, s44 = sections(DOC)
chk("the rollback restore lines are exactly sw.js, manifest, index.html in section 3 and in 4.4, one fence each (all fences are read)", order_ok(DOC))
STRUCT = {k: m for k, m in MT.items() if k.startswith("R5-2")}
STRUCT["R5-2 a second copy of the 4.4 fence at the end"] = DOC + M["R5-2 a second copy of the 4.4 fence at the end"]
STRUCT["R5-2 a second 4.4 fence with index before sw"] = DOC + M["R5-2 a second 4.4 fence with index before sw"]
ord_missed = [k for k in ("R5-2 swapped lines in the section 3 fence (index before sw)", "R5-2 swapped adjacent lines in the 4.4 fence",
                          "R5-2 a second section 3 fence with index before sw", "R5-2 a duplicated section 3 fence",
                          "R5-2 a restore line repeated inside the section 3 fence", "R5-2 a second copy of the 4.4 fence at the end",
                          "R5-2 a second 4.4 fence with index before sw") if order_ok(STRUCT[k])]
chk("the order check over all fences rejects every reordered or repeated rollback fence", not ord_missed, ord_missed)
lint_second = [k for k in ("R5-2 a second section 3 fence with index before sw", "R5-2 a second copy of the 4.4 fence at the end",
                           "R5-2 a second 4.4 fence with index before sw", "R5-2 swapped lines in the section 3 fence (index before sw)")
               if not G.lint_allowlist(allow_for(STRUCT[k]), CANON, EXC)]
chk("even when the allowlist is regenerated from such a document (the pin passes), the allowlist lint rejects the rollback order", not lint_second, lint_second)
R62 = {k: DOC + m for k, m in M.items() if k.startswith(("R6-2", "R7-2"))}
R62.update({k: m for k, m in MT.items() if k.startswith(("R6-2", "R7-2"))})
OUTRIGHT = {"BACKSLASH-BEFORE-TRAILING-SPACE", "BACKSLASH-NOT-AT-END-OF-LINE", "COMMENT-ENDS-IN-BACKSLASH",
            "CONTINUATION-AFTER-OPEN-QUOTE", "CONTINUATION-WITH-OPEN-QUOTE", "SPACE-RUN-INSIDE-QUOTES", "BACKSLASH-INSIDE-QUOTES"}
r62_pin = [k for k, t in R62.items() if run(t, allow=allow_for(t)) and not all(v[0] in OUTRIGHT for v in run(t, allow=allow_for(t)))]
chk("R6-2: with the allowlist regenerated from the mutated document the pin passes (that is the reviewer error under test), unless the document check refuses the line outright", not r62_pin, r62_pin)
r62_lint = [k for k, t in R62.items() if not G.lint_allowlist(allow_for(t), CANON, EXC)]
chk("R6-2, R7-2: the allowlist lint (FILE_OPS exact lines in exact order; any entry that names the site and has a redirection, cd, a variable, a path-qualified binary, a backslash or a file-operation word) rejects all %d of them" % len(R62), not r62_lint, r62_lint)
r72_ord = [k for k, t in R62.items() if k.startswith("R7-2") and order_ok(t)]
chk("R7-2: order_ok reads the whole document: a writing line outside sections 3 and 4.4 fails it", not r72_ord, r72_ord)
R75 = {k: DOC + m for k, m in M.items() if k.startswith("R7-5")}
r75_pin = [k for k, t in R75.items() if not run(t, allow=allow_for(t))]
chk("R7-5: a continuation or a backslash inside quotes fails the document check even when the allowlist is regenerated from it (%d forms)" % len(R75), not r75_pin, r75_pin)
CONT_LINES = [i for i, x in enumerate(DOC.split("\n")) if x.endswith("\\")]
_lines = DOC.split("\n")
SPACED = {}
for _i in CONT_LINES:
    _l = list(_lines)
    _l[_i] = _l[_i] + "  "
    SPACED["spaces after the continuation backslash of line %d" % (_i + 1)] = "\n".join(_l)
sp_missed = [k for k, t in SPACED.items() if not run(t) or not run(t, allow=allow_for(t))]
chk("R8-3: spaces after ANY continuation backslash of the guide (%d lines) fail, with the real and with a regenerated allowlist" % len(SPACED), not sp_missed and len(SPACED) >= 10, sp_missed)
R8 = {k: m for k, m in MT.items() if k.startswith("R8-2")}
r8_out = [k for k, t in R8.items() if not run(t, allow=allow_for(t))]
chk("R8-2: the three attacks of the R8 report and an escaped final backslash are refused by the document check whatever the allowlist says (%d forms)" % len(R8), not r8_out, r8_out)
R8C = {k: m for k, m in MT.items() if k.startswith("R8-3")}
r8c = [k for k, t in R8C.items() if not run(t)]
chk("R8-3: splitting, removing or re-wrapping a continuation fails against the real allowlist (the layout of a continuation is pinned; %d controls)" % len(R8C), not r8c, r8c)
chk("R8-2: a continuation keeps its backslash in the logical line, so an allowlist entry shows every join",
    any(" \\ " in e for e in ALLOW[None]) and all(e.count(" \\ ") == 0 for e in ALLOW["deploy-site"] + ALLOW["deploy-first-install"]))
LS = {
    "a \\": (True, set()), "a \\ ": (False, {"space-after-backslash"}), "a\\ b": (False, {"inner-backslash"}),
    "a \\\\": (False, {"inner-backslash"}), "# keep \\": (False, {"comment-backslash"}), "x # keep \\": (False, {"comment-backslash"}),
    "echo 'a \\": (False, set()), "echo \"a \\": (False, set()), "x#y \\": (True, set()), "echo 'a' \\": (True, set()),
    "s#a#b# \\": (True, set()), "": (False, set()),
}
ls_bad = [k for k, v in LS.items() if G.line_scan(k) != v]
chk("R8-2: line_scan follows bash continuation rules (%d cases)" % len(LS), not ls_bad, [(k, G.line_scan(k)) for k in ls_bad])
QP = {
    "echo 'a  b'": {"run"}, 'echo "a  b"': {"run"}, "echo 'a b' c   d": set(), "echo \"a\\\" b\"": {"backslash"},
    "echo 'a\\n'": set(), "echo 'a\\ b'": {"backslash"}, "echo 'a\\": {"backslash", "open"}, 'echo "a\\': {"backslash", "open"},
    "echo it's": {"open"}, "echo x # it's  ok": {"open", "run"}, "echo \\'a  b": set(), "printf '%s\\n' x": set(),
    "curl -w '%{http_code}\\n' x": set(), 'echo "a" "b"': set(), "echo 'a\\1'": {"backslash"},
}
qp_bad = [k for k, v in QP.items() if G.quote_problems(k) != v]
chk("R7-5: quote_problems scans like bash (%d cases)" % len(QP), not qp_bad, [(k, G.quote_problems(k)) for k in qp_bad])
chk("R7-5 control: a backslash plus a letter inside single quotes (the curl -w format) still passes", not run(DOC + fence("printf '%s\\n' x"), allow=allow_for(DOC + fence("printf '%s\\n' x"))))
r62_ord = [k for k in R62 if ("fence" in k or "second 4.4" in k) and order_ok(R62[k])]
chk("R6-2: order_ok counts every fence opener (backticks or tildes, any info string) and rejects a second fence of any kind", not r62_ord, r62_ord)
chk("R6-2: the six restore lines and the three backup lines are compared as full exact strings (extension changes fail order_ok too)",
    all(not order_ok(t) for k, t in R62.items() if k.startswith("R6-2 extension") or k.startswith("R6-2 a restore with options")) and G.RESTORES == WANT3 + WANT44)
chk("section 3 cites section 4.4 for the previous service worker", "section 4.4" in s3)
chk("no updater is started by hand in the document",
    "sensorlens_cameras_update.py --" not in DOC and "--force" not in DOC.replace("--force-", ""))
chk("no long dash in the document or the allowlist",
    not any(ch in (DOC + read(AL)) for ch in ("\u2013", "\u2014")))
chk("allowlist lint passes on the allowlist file (headers, format, docs/DEPLOY.md content, every other known document)",
    not G.lint_file(AL, REPO, CANON, EXC_ALL) and not G.lint_allowlist(ALLOW, CANON, EXC), G.lint_file(AL, REPO, CANON, EXC_ALL)[:3])
chk("the exceptions file passes the header and format lint", not G.lint_headers(EXC_PATH, REPO), G.lint_headers(EXC_PATH, REPO)[:3])
chk("control: a leading-space line and a line with runs of spaces outside quotes still pass",
    not run(DOC.replace("\nsudo nginx -t && sudo systemctl reload nginx", "\n    sudo   nginx -t  &&  sudo systemctl reload nginx", 1)))
chk("every lint exception is an allowlist entry and the list stays short (at most 12)", len(EXC) <= 12 and not [b for b in G.lint_allowlist(ALLOW, CANON, EXC) if "exception" in b[0]], len(EXC))


def plus(entry, scope=None):
    a = {k: list(v) for k, v in ALLOW.items()}
    a.setdefault(scope, []).append(entry)
    return a


LINT = {
    "x->/etc": ("echo x->/etc/nginx/sites-available/sensorlens", None),
    "printf x->": ("printf x->/etc/nginx/sites-available/sensorlens", None),
    "1<>": ("echo x 1<>/etc/nginx/sites-available/sensorlens", None),
    "<> alone": ("echo x <>web/i", None),
    ">file glued": ("echo x >web/i", None),
    "file> glued": ("echo x> web/i", None),
    "//etc": ("sort -o //etc/nginx/sites-available/sensorlens inbox", None),
    "// path in a copy": ("sudo cp a //var/lib/www/", None),
    "find -delete": ("find site -delete", None),
    "find -exec": ("find site -exec rm {} +", None),
    "sort -o": ("sort -o web/i inbox", None),
    "sort -ro": ("sort -ro web/i inbox", None),
    "dot sourcing": (". ./x.sh", None),
    "dot sourcing after &&": ("true && . ./x.sh", None),
    "source": ("source ./x.sh", None),
    "python2 -c": ("python2 -c 'print(1)'", None),
    "python3 -c": ("python3 -c 'print(1)'", None),
    "python3.12": ("python3.12 x.py", None),
    "xargs": ("ls | xargs cp", None),
    "eval": ("eval x", None),
    "exec": ("exec x", None),
    "bash -c": ("bash -c 'x'", None),
    "sh -lc": ("sh -lc 'x'", None),
    "command substitution": ("echo $(x)", None),
    "rsync in the document scope": ("sudo rsync -a x y", None),
    "rsync with the exclude pair in first-install": (SHARED, "deploy-first-install"),
    "exclude pair outside deploy-site": (SHARED.replace("rsync -a ", "rsync -a --exclude='/lenses.json' ", 1), None),
    "--ignore-existing in the document scope": (FIRST, None),
    "--ignore-existing in deploy-site": (FIRST, "deploy-site"),
    "systemctl start of another unit": ("sudo systemctl start nginx", None),
    "recovery with --force": ("sudo systemctl start sensorlens-cameras.service --force", None),
    "--once": ("sudo x --once", None),
    "updater name": ("sudo cp x <INSTALL_DIR>/sensorlens_update.py", None),
    "conta-foto": ("x conta-foto.py", None),
    "site/ copy": ("sudo cp site/sw.js <DOCROOT>/obiettivi/sw.js", None),
    "rollback restore from the repo": ("sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.js <DOCROOT>/obiettivi/sw.js ; true", None),
    "a restore line repeated": (WANT3[0], None),
    "a restore of another file": ("sudo cp -p <DOCROOT>/obiettivi/privacy-cookie.v<prev>.html <DOCROOT>/obiettivi/privacy-cookie.html", None),
    "an unknown scope header": ("x", "deploy-other"),
    "R6-2 cp -p from BACKUP_DIR": ("sudo cp -p <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 cp -p from a relative path": ("sudo cp -p ./lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 cp -p -L out of the docroot": ("sudo cp -p -L <DOCROOT>/obiettivi/lenses.json /tmp/x", None),
    "R6-2 cp -a from BACKUP_DIR": ("sudo cp -a <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 cp -p --target-directory": ("sudo cp -p --target-directory=<DOCROOT>/obiettivi x", None),
    "R6-2 mv": ("sudo mv <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 install": ("sudo install -m 644 <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 tee": ("cat x | sudo tee <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 dd": ("sudo dd if=x of=<DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 rsync from BACKUP_DIR": ("sudo rsync -a <BACKUP_DIR>/ <DOCROOT>/obiettivi/", None),
    "R6-2 ln": ("sudo ln -sf <BACKUP_DIR>/lenses.json <DOCROOT>/obiettivi/lenses.json", None),
    "R6-2 rm in the docroot": ("sudo rm -rf <DOCROOT>/obiettivi/lens-img", None),
    "R6-2 sed -i in the docroot": ("sudo sed -i s/a/b/ <DOCROOT>/obiettivi/index.html", None),
    "R6-2 curl -o into the docroot": ("sudo curl -o <DOCROOT>/obiettivi/lenses.json https://x", None),
    "R6-2 a restore with another source extension": ("sudo cp -p <DOCROOT>/obiettivi/sw.v<prev>.html <DOCROOT>/obiettivi/sw.js", None),
    "R6-2 a restore with another destination extension": ("sudo cp -p <DOCROOT>/obiettivi/index.v<prev>.js <DOCROOT>/obiettivi/index.html", None),
    "R6-2 a FILE_OPS line in a block scope": (G.BACKUPS[0], "deploy-site"),
    "R6-2 a backup line repeated": (G.BACKUPS[0], None),
    "R7-2 cat with a spaced redirection": ("cat x > <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 printf with a redirection": ("printf '%s\\n' x > <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 awk with a redirection": ("awk 'BEGIN{print 1}' > <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 /bin/cp": ("sudo /bin/cp -a /tmp/x <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 /usr/bin/install": ("sudo /usr/bin/install -m 644 /tmp/x <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 c backslash p": ("sudo c\\p -a /tmp/x <DOCROOT>/obiettivi/lenses.json", None),
    "R7-2 a variable holding the docroot": ("TARGET=<DOCROOT>/obiettivi", None),
    "R7-2 cd into the docroot": ("cd <DOCROOT>/obiettivi", None),
    "R7-2 a literal /srv path": ("sudo cp -a /tmp/x /srv/sensorlens/obiettivi/lenses.json", None),
    "R7-2 a lowercase placeholder": ("sudo install -m 644 /tmp/x <docroot>/obiettivi/lenses.json", None),
    "R7-2 a /var/www path with a redirection": ("echo x >/var/www/html/index.html", None),
    "R7-2 a mixed case placeholder with a variable": ("D=<DocRoot>/x", None),
    "a fourth rollback restore": ("sudo cp -p <DOCROOT>/obiettivi/privacy.v<prev>.html <DOCROOT>/obiettivi/privacy-cookie.html", None),
}
lint_missed = [k for k, (e, sc) in LINT.items() if not G.lint_allowlist(plus(e, sc), CANON, EXC)]
lint_missed += ["(as an exception) " + k for k, (e, sc) in LINT.items()
                if k.startswith(("R6-2", "R7-2")) and not G.lint_allowlist(plus(e, sc), CANON, EXC | {e})]
chk("the allowlist lint rejects every dangerous or risky entry (%d cases)" % len(LINT), not lint_missed, lint_missed)
a2 = {k: list(v) for k, v in ALLOW.items()}
a2[None].remove(WANT3[0])
a3 = {k: list(v) for k, v in ALLOW.items()}
a3["deploy-site"].remove(SHARED)
a4 = {k: list(v) for k, v in ALLOW.items()}
a4[None].append(SHARED)
chk("the lint rejects a missing rollback line, a missing canonical line and a canonical line allowed outside its block",
    bool(G.lint_allowlist(a2, CANON, EXC)) and bool(G.lint_allowlist(a3, CANON, EXC)) and bool(G.lint_allowlist(a4, CANON, EXC)))
a5 = {k: [e for e in v if e != "python3 scripts/set-site-url.py https://<SERVER_NAME>/ # your public URL (see README)"] for k, v in ALLOW.items()}
chk("a lint exception that is no longer an allowlist entry is reported (the lists stay in step)",
    any("exception" in b[0] for b in G.lint_allowlist(a5, CANON, EXC)))
SMUGGLED = "echo x->/etc/nginx/sites-available/sensorlens"
chk("a smuggled line that a reviewer allowlisted passes the pin but the allowlist lint fails it (the second guard)",
    not run(DOC + fence(SMUGGLED), allow=allow_for(DOC + fence(SMUGGLED)))
    and bool(G.lint_allowlist(allow_for(DOC + fence(SMUGGLED)), CANON, EXC)))

def _al_text():
    return read(AL)


def _doc_with_allow(entries):
    return {k: list(v) for k, v in entries.items()}


sw1 = {k: list(v) for k, v in ALLOW.items()}
sw1[None][10], sw1[None][11] = sw1[None][11], sw1[None][10]
dup1 = {k: list(v) for k, v in ALLOW.items()}
dup1[None].insert(5, dup1[None][5])
del1 = {k: list(v) for k, v in ALLOW.items()}
del del1[None][7]
chk("an allowlist with two entries swapped, one entry repeated or one entry missing fails the pin on the real document",
    bool(run(DOC, allow=sw1)) and bool(run(DOC, allow=dup1)) and bool(run(DOC, allow=del1)))
chk("the allowlist and exceptions files refuse U+1680 and every other non-ASCII whitespace, control and format character",
    bool(G.allowlist_problems(_al_text() + "+ a\u1680b\n")) and bool(G.allowlist_problems(_al_text() + "+ a\u00a0b\n"))
    and bool(G.allowlist_problems(_al_text() + "+ a\tb\n")) and bool(G.allowlist_problems(_al_text() + "+ a\r\n"))
    and not G.allowlist_problems(_al_text()) and not G.allowlist_problems(read(EXC_PATH)))
with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8", newline="") as _t:
    _t.write(_al_text() + "+ x\u1680y\n")
    _bad_al = _t.name
try:
    G.load_allow(_bad_al, "docs/DEPLOY.md")
    _refused = False
except AssertionError:
    _refused = True
finally:
    os.unlink(_bad_al)
chk("load_allow refuses an allowlist file that holds U+1680", _refused)
BADWS = [chr(c) for c in range(0x110000) if not 0xD800 <= c < 0xE000 and G.is_bad_char(chr(c))]
chk("every code point that str.split() would drop (c.isspace()) other than ASCII space and LF is classed as a bad character (%d code points checked, %d bad)" % (0x110000, len(BADWS)),
    all(G.is_bad_char(chr(c)) for c in range(0x110000) if not 0xD800 <= c < 0xE000 and chr(c).isspace() and chr(c) not in " \n")
    and all(G.is_bad_char(chr(c)) for c in range(0x110000) if not 0xD800 <= c < 0xE000 and __import__("unicodedata").category(chr(c)) == "Zs" and chr(c) != " "))
sweep_missed = []
for ch in BADWS:
    if not run(DOC + "\n" + ch + "\n"):
        sweep_missed.append(("line of only", hex(ord(ch))))
    if not run(DOC.replace("sudo systemctl daemon-reload", "sudo" + ch + "systemctl daemon-reload", 1)):
        sweep_missed.append(("replacing a space", hex(ord(ch))))
chk("sweep: a line of only that character, and that character replacing a space of an allowlisted command, both fail for every one of the %d bad code points" % len(BADWS),
    not sweep_missed, sweep_missed[:5])
import shutil
ROOT = tempfile.mkdtemp()
os.makedirs(ROOT + "/docs")
OTHER = "# Other\n\nA note.\n"
for _n, _t in (("DEPLOY.md", DOC), ("other.md", OTHER), ("play-android-app.md", APP)):
    with open(ROOT + "/docs/" + _n, "w", encoding="utf-8", newline="") as _f:
        _f.write(_t)
COMB = ROOT + "/allow.txt"
with open(COMB, "w", encoding="utf-8", newline="") as _f:
    _f.write(read(AL) + "\n[docs/other.md]\n+ # Other\n+ A note.\n")
OTH = G.load_allow(COMB, "docs/other.md")
DOCS2 = G.DOCS + ["docs/other.md"]
chk("R6-4: a document reads only its own sections: DEPLOY.md ignores [docs/other.md], other.md ignores the DEPLOY.md headers",
    G.load_allow(COMB, "docs/DEPLOY.md") == ALLOW and OTH == {None: ["# Other", "A note."]}
    and not G.check(ROOT + "/docs/DEPLOY.md", "docs/DEPLOY.md", G.load_allow(COMB, "docs/DEPLOY.md"), CANON)
    and not G.check(ROOT + "/docs/other.md", "docs/other.md", OTH))
chk("R6-4: a document whose section is missing fails (unknown documents are ignored, not trusted)",
    bool(G.check(ROOT + "/docs/other.md", "docs/other.md", G.load_allow(AL, "docs/other.md"))))
with open(ROOT + "/docs/other.md", "w", encoding="utf-8", newline="") as _f:
    _f.write(OTHER + "An extra line.\n")
chk("R6-4: an extra or edited line in the second document fails against its own section",
    bool(G.check(ROOT + "/docs/other.md", "docs/other.md", OTH)))
chk("R6-4: lint_file passes on the combined file when the second document is in DOCS and exists",
    not G.lint_file(COMB, ROOT, CANON, EXC_ALL, DOCS2), G.lint_file(COMB, ROOT, CANON, EXC_ALL, DOCS2)[:3])


def _hdr(extra, docs=DOCS2, root=ROOT, base=None):
    with open(ROOT + "/h.txt", "w", encoding="utf-8", newline="") as _f:
        _f.write((base if base is not None else read(AL)) + extra)
    return G.lint_headers(ROOT + "/h.txt", root, docs)


HDR = {
    "a header naming a document that is not in DOCS": ("\n[docs/nope.md]\n+ x\n", G.DOCS),
    "a header naming a file that does not exist": ("\n[docs/ghost.md]\n+ x\n", DOCS2 + ["docs/ghost.md"]),
    "a typo in a block name": ("\n[docs/DEPLOY.md#deploy-sit]\n+ x\n", DOCS2),
    "a block of a document that has none": ("\n[docs/other.md#deploy-site]\n+ x\n", DOCS2),
    "an empty block name": ("\n[docs/DEPLOY.md#]\n+ x\n", DOCS2),
    "a repeated header": ("\n[docs/DEPLOY.md#deploy-site]\n+ x\n", DOCS2),
    "a typo in the document name": ("\n[docs/DEPLOY.mdd]\n+ x\n", DOCS2),
    "an entry written with a leading space": ("\n[docs/other.md]\n + x\n", DOCS2),
    "an entry written without the space": ("\n[docs/other.md]\n+x\n", DOCS2),
    "an empty entry": ("\n[docs/other.md]\n+ \n", DOCS2),
    "free text in the file": ("\n[docs/other.md]\nnote\n", DOCS2),
}
hdr_missed = [k for k, (x, d) in HDR.items() if not _hdr(x, d)]
with open(ROOT + "/h2.txt", "w", encoding="utf-8", newline="") as _f:
    _f.write("+ x\n[docs/DEPLOY.md]\n")
hdr_missed += [] if G.lint_headers(ROOT + "/h2.txt", ROOT, DOCS2) else ["an entry before any header"]
chk("R6-4: lint_headers rejects %d wrong headers or lines (unknown document, missing file, block typo, repeated header, stray text, entry before a header)" % (len(HDR) + 1),
    not hdr_missed, hdr_missed)
os.remove(ROOT + "/docs/other.md")
chk("R6-4: a header whose file was removed fails the lint", bool(G.lint_headers(COMB, ROOT, DOCS2)))
with open(ROOT + "/docs/other.md", "w", encoding="utf-8", newline="") as _f:
    _f.write(OTHER)
with open(COMB, "a", encoding="utf-8", newline="") as _f:
    _f.write("+ sudo cp -p ./x <DOCROOT>/obiettivi/y\n+ echo x->/etc/nginx/sites-available/sensorlens\n")
chk("R6-4: the risky-shape and file-operation rules also run on the entries of every other known document",
    len(G.lint_file(COMB, ROOT, CANON, EXC_ALL, DOCS2)) >= 2, G.lint_file(COMB, ROOT, CANON, EXC_ALL, DOCS2)[:3])
OPLINE = "sudo cp -p <DOCROOT>/a.txt <DOCROOT>/b.txt"
OPLINE2 = "sudo cp -p <DOCROOT>/c.txt <DOCROOT>/d.txt"


def _comb(entries, exc_extra=""):
    with open(ROOT + "/c2.txt", "w", encoding="utf-8", newline="") as _f:
        _f.write(read(AL) + "\n[docs/other.md]\n+ # Other\n+ A note.\n" + "".join("+ " + e + "\n" for e in entries))
    return ROOT + "/c2.txt"


def _lf(entries, fo=None, exc=None):
    old = dict(G.FILE_OPS)
    if fo is not None:
        G.FILE_OPS["docs/other.md"] = fo
    try:
        return G.lint_file(_comb(entries), ROOT, CANON, exc if exc is not None else EXC_ALL, DOCS2)
    finally:
        G.FILE_OPS.clear()
        G.FILE_OPS.update(old)


chk("R7-3: FILE_OPS is per document: a second document's own list passes, and does not touch the DEPLOY.md list",
    not _lf([OPLINE], [OPLINE]) and not _lf([OPLINE, OPLINE2], [OPLINE, OPLINE2]), _lf([OPLINE], [OPLINE])[:2])
r73 = {
    "the line is in no FILE_OPS list": bool(_lf([OPLINE])),
    "the second document lists it but the entry is missing": bool(_lf([], [OPLINE])),
    "two lines swapped against the list": bool(_lf([OPLINE2, OPLINE], [OPLINE, OPLINE2])),
    "a line repeated": bool(_lf([OPLINE, OPLINE], [OPLINE])),
    "an extra file operation line of the second document": bool(_lf([OPLINE, OPLINE2], [OPLINE])),
}
chk("R7-3: the second document's FILE_OPS list is exact, ordered and counted (%d cases)" % len(r73), all(r73.values()), [k for k, v in r73.items() if not v])
SHAPE = "python3 other.py"
exc_ok = {"docs/DEPLOY.md": EXC, "docs/other.md": {SHAPE}}
exc_bad1 = {"docs/DEPLOY.md": EXC, "docs/other.md": {"python3 ghost.py"}}
exc_bad2 = {"docs/DEPLOY.md": EXC | {SHAPE}, "docs/other.md": set()}
exc_bad3 = {"docs/DEPLOY.md": EXC, "docs/ghost.md": {SHAPE}}
chk("R7-3: exceptions are per document: an exception of the second document passes for it, one that is an entry of another document or of none fails, a document that is not in DOCS fails",
    not _lf([SHAPE], [], exc_ok) and bool(_lf([SHAPE], [], {"docs/DEPLOY.md": EXC})) and bool(_lf([SHAPE], [], exc_bad1))
    and bool(_lf([SHAPE], [], exc_bad2)) and bool(_lf([SHAPE], [], exc_bad3)))
with open(ROOT + "/e.txt", "w", encoding="utf-8", newline="") as _f:
    _f.write("[docs/DEPLOY.md]\n+ x\n[docs/other.md]\n+ y\n[docs/ghost.md]\n+ z\n")
chk("R7-3: load_exceptions returns one set per document and lint_headers flags a header of an unknown document",
    G.load_exceptions(ROOT + "/e.txt") == {"docs/DEPLOY.md": {"x"}, "docs/other.md": {"y"}, "docs/ghost.md": {"z"}}
    and any("not in the known DOCS" in b[0] for b in G.lint_headers(ROOT + "/e.txt", ROOT, DOCS2)))
shutil.rmtree(ROOT)
print("allowlist entries: doc %d | site block %d | first-install block %d" % (
    len(ALLOW[None]), len(ALLOW["deploy-site"]), len(ALLOW["deploy-first-install"])))
print("%d failure(s)" % len(FAILS))
sys.exit(1 if FAILS else 0)
