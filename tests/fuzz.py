#!/usr/bin/env python3
"""tests/fuzz.py [N] [SEED]: random walks through `setup` and the disk screens, wizard-rs beside this port.

Both get the same random keys in a tmux pane each, some walks with a resize on the way; the screen
is compared at every stop, and stdout (evaluated by bash), stderr and the exit code at the end.
In half the walks the first text line is reached at once, where most of the keys mean something.
Prints the seed of each walk that differs; exit 1 when one does. Env: BIN, RUST as vs-rust.sh.
"""
import os, pathlib, random, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = pathlib.Path.home()
BINS = {
    "rust": os.environ.get("RUST", f"{HOME}/Work/wizard-rs/target/x86_64-unknown-linux-musl/release/omarchy-wizard-rs"),
    "blood": os.environ.get("BIN", str(ROOT / "omarchy-wizard-blood")),
}
OMARCHY = os.environ.get("OMARCHY_SRC", f"{HOME}/Work/omarchy")
SHARE = os.environ.get("OMARCHY_ISO_SRC", f"{HOME}/Work/omarchy-iso-quattro") + "/configs/airootfs/usr/share/omarchy-iso"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1

MOVES = ["Up", "Down", "Left", "Right", "Home", "End", "PageUp", "PageDown", "Tab", "BTab"]
EDITS = ["BSpace", "Delete", "C-a", "C-e", "C-b", "C-f", "C-d", "C-h", "C-u", "C-k", "C-w", "C-n", "C-p", "C-j",
         "M-b", "M-f", "M-d", "M-BSpace", "C-Left", "C-Right", "M-Left", "F1", "F5", "Insert", "S-Up", "C-Delete"]
TEXT = list("abeghijklnoruyGYN'\"$ \\-_1") + ["ø", "é", "日", "本", "한", "😀", "Å"]
ENDS = ["Enter"] * 6 + ["Escape", "C-c"]
TMP = pathlib.Path(tempfile.mkdtemp())


def tmux(*a):
    return subprocess.run(["tmux", "-L", "wzfuzz", *a], capture_output=True, text=True).stdout


def send(k):
    for v in BINS:
        tmux("send-keys", "-t", v, *(["-l", k] if k in TEXT else [k]))


def same(tag):
    a, b = TMP / "a", TMP / "b"
    for d, v in ((a, "rust"), (b, "blood")):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
        (d / tag).write_text(tmux("capture-pane", "-p", "-e", "-t", v))
    r = subprocess.run([ROOT / "tests/visdiff.py", a, b], capture_output=True, text=True)
    return "" if r.returncode == 0 else r.stdout


def result(v):
    """What a shell that evals the answers ends up with, and stderr and the exit code."""
    names = "language keyboard keyboard_label keyboard_input_method keyboard_xkb_layout defer_provisioning " \
            "timezone username password hostname disk install_target only_disk resume_stage"
    script = f'. "$1" 2>/dev/null; for v in {names}; do printf "%s=%s\\n" "$v" "${{!v}}"; done; ' \
             'if [[ -n $password_hash ]]; then s=${password_hash#\\$6\\$}; ' \
             '[[ $(printf %s "$password" | openssl passwd -6 -stdin -salt "${s%%\\$*}") == "$password_hash" ]] && echo hash ok; fi'
    out = (TMP / f"{v}.out").read_text()
    if out.startswith("{"):
        ans = out
    else:
        ans = subprocess.run(["bash", "-c", script, "_", TMP / f"{v}.out"], capture_output=True, text=True).stdout
    rc = TMP / f"{v}.rc"
    return ans, (TMP / f"{v}.err").read_text(), rc.read_text() if rc.exists() else "running"


def walk(seed):
    r = random.Random(seed)
    w, h = r.choice([(120, 36), (120, 36), (80, 24), (100, 30), (50, 20), (133, 50)])
    lsblk = ROOT / "fixtures" / r.choice(["one.json", "two.json"])
    lang = r.choice(["en", "de", "ru", "ja", "el"])
    common = f"-logo /usr/share/omarchy/logo.txt -lsblk {lsblk} -free {r.choice(['yes', 'no'])} -uefi {r.choice(['yes', 'no'])}"
    setup = r.random() < 0.8
    args = f"setup -i18n {SHARE}/i18n {common}" if setup else f"-i18n {ROOT}/i18n -lang {lang} {common}"
    env = (f"OMARCHY_PATH={OMARCHY} OMARCHY_ISO_SHARE={SHARE} OMARCHY_NO_GEO=1 OMARCHY_TIMEZONES_FILE={TMP}/zones "
           f"PRESET_FILE={TMP}/{r.choice(['none', 'none', 'none', 'lang', 'kbd'])} TRY_LAYER=/nonexistent "
           f"OMARCHY_NO_GREETER={r.choice('011')} OMARCHY_OEM={r.choice('0001')} OMARCHY_GREETER_READY_FILE={TMP}/ready")
    for v, b in BINS.items():
        for x in ("out", "err", "rc"):
            (TMP / f"{v}.{x}").unlink(missing_ok=True)
        f = TMP / v
        tmux("new-session", "-d", "-s", v, "-x", str(w), "-y", str(h),
             f"env {env} {b} {args} >{f}.out 2>{f}.err; echo $? >{f}.rc; sleep 60")
    time.sleep(0.35)
    if setup and r.random() < 0.5:  # to the username
        for _ in range(5):
            if "sername" in tmux("capture-pane", "-p", "-t", "rust"):
                break
            send("Enter")
            time.sleep(0.2)
    log, bad = [], same("start")
    for n in range(r.randint(8, 26)):
        if bad:
            break
        burst = []
        kind = r.random()
        if kind < 0.2:
            burst = [r.choice(TEXT) for _ in range(r.randint(1, 5))]
        elif kind < 0.35:
            burst = [r.choice(MOVES) for _ in range(r.randint(1, 5))]
        elif kind < 0.75:  # words, edited: the text lines' keys do nothing on an empty one
            burst = [r.choice(TEXT + [" "] * 8) for _ in range(r.randint(4, 9))]
            for _ in range(r.randint(2, 5)):
                burst.append(r.choice(EDITS + ["Left", "Left", "Home", "End", "Delete"]))
            burst.append(r.choice(TEXT))
        elif kind < 0.8:
            w, h = max(30, w + r.randint(-20, 20)), max(17, h + r.randint(-8, 8))
            for v in BINS:
                tmux("resize-window", "-t", v, "-x", str(w), "-y", str(h))
            log.append(f"[{w}x{h}]")
            time.sleep(0.25)
        # a plausible user now and then, or few walks get past the username
        if r.random() < 0.25:
            burst = ["C-u", "a", "Enter"]
        elif r.random() < 0.4:
            burst.append(r.choice(ENDS))
        for k in burst:
            send(k)
            if k == "Escape":
                time.sleep(0.06)
        log += burst
        time.sleep(0.16)
        bad = same(f"step{n}")
        if bad:  # one of the two was slower: look once more
            time.sleep(0.5)
            send("F1")
            time.sleep(0.15)
            bad = same(f"step{n}")
        if all((TMP / f"{v}.rc").exists() for v in BINS):
            break
    a, b = result("rust"), result("blood")
    if not bad and a != b:
        bad = f"  rust  {a}\n  blood {b}\n"
    for v in BINS:
        tmux("kill-session", "-t", v)
    return bad, log, a[2].strip()


(TMP / "zones").write_text("Africa/Abidjan\nAmerica/New_York\nEurope/Athens\nEurope/Oslo\nUTC\n")
(TMP / "lang").write_text('{"language":"nb"}')
(TMP / "kbd").write_text('{"keyboard":"Norwegian","timezone":"Europe/Oslo"}')
fails, ends = 0, {}
try:
    for i in range(SEED, SEED + N):
        bad, log, rc = walk(i)
        ends[rc] = ends.get(rc, 0) + 1
        if bad:
            fails += 1
            print(f"## seed {i}: {' '.join(log)}\n{bad}", flush=True)
finally:
    tmux("kill-server")
    shutil.rmtree(TMP)
print(f"{N - fails}/{N} walks identical; exit codes seen: {ends}")
sys.exit(1 if fails else 0)
