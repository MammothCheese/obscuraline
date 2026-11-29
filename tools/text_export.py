#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Every piece of text the game has, numbered, in two CSVs, to find and change words by number.

    python tools/text_export.py

docs/all_text.csv: everything, file by file (the unused puzzles' words too).
docs/shown_text.csv: only what the game still shows, in the order a normal playthrough meets it: the title, then
chapter by chapter (its pages, its card, the puzzle's own words, its plaque, the pages after, what it gives), the
heart, the credits, the workshop; then the Enoden, the endless line and developer mode.

Columns: no, (shown_text: when), where (the screen or puzzle), kind, key (what it is), text, file, line (where to
change it). From content/script.txt (the chapters' titles, cards, pages and plaques; the [ui] strings; the
credits), lines.txt and enoden.txt (station and line names), puzzles.txt (message lists) and the firmware's own
sources (words written in the code itself: its quoted capitals, not debug output). Changing a word: edit it at
file:line, then rebuild.

"Still shown": a [ui] string whose T_ name the firmware uses outside the puzzles no chapter plays, words in the code
of those files, and every chapter, station and line in the content. (A string used only on a path the game no longer
takes may still be listed: the sources are read, not run.)
"""
import csv, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "firmware/src"

UI_GROUP = {"tr": "driving", "en": "Enoden", "el": "endless", "map": "map", "menu": "title menu", "title": "title", "bp": "train blueprint",
            "unlock": "rewards", "sig": "your melody", "heart": "the heart", "loop": "the loop", "rh": "rides", "sh": "depot yard",
            "sw": "signal control", "ex": "exchange", "rx": "beach radio", "sq": "junction", "wt": "driver's watch", "gh": "ghost signal",
            "ph": "the negative", "pa": "pantograph (unused)", "rg": "shrine door", "bd": "key cabinet", "sf": "station safe",
            "mb": "music box", "rd": "fog horn", "ci": "driver's log", "dev": "developer mode", "ws": "workshop", "esc": "old watch (unused)",
            "gt": "gear board (unused)", "gb": "gear board (unused)", "mw": "masterwork (unused)", "rb": "robots", "mv": "sliding cabinet (unused)",
            "cb": "sliding cabinet (unused)", "as": "celestial clock (unused)", "play": "everywhere", "home": "everywhere", "help": "puzzle cards",
            "keep": "puzzle cards"}
SKIP_FILES = {"usb.c", "ota.c", "platform.c", "recovery.c", "lcd.c", "libc.c", "midi_uart.c", "bootguard.h", "store.h", "smk_wheel.h", "uac_fir.h", "obscura.c", "gfx.c"}
NAME = {"g_travel.c": "driving", "g_rhythm.c": "rides", "g_radio.c": "beach radio", "g_exchange.c": "exchange", "g_seq.c": "junction",
        "g_watch.c": "driver's watch", "g_ghost.c": "ghost signal", "g_photo.c": "the negative", "g_switch.c": "signal control",
        "g_shunt.c": "depot yard", "g_bird.c": "key cabinet", "g_safe.c": "station safe", "g_reeds.c": "fog horn", "g_musicbox.c": "music box",
        "g_cipher.c": "driver's log", "g_rings.c": "shrine door", "g_robot.c": "workshop robots", "mo_story.c": "map and story",
        "mo_main.c": "game", "mo_ui.c": "interface"}
# puzzles.txt `type` -> the file that plays it
TYPE_FILE = {"safe": "g_safe.c", "bird": "g_bird.c", "watch": "g_watch.c", "reeds": "g_reeds.c", "musicbox": "g_musicbox.c",
             "cipher": "g_cipher.c", "switches": "g_switch.c", "exchange": "g_exchange.c", "rings": "g_rings.c", "shunting": "g_shunt.c",
             "photo": "g_photo.c", "ghost": "g_ghost.c", "robot": "g_robot.c", "radio": "g_radio.c", "sequencer": "g_seq.c",
             "pantograph": "g_panto.c", "escapement": "g_escapement.c", "gearboard": "g_gearboard.c", "slider": "g_slider.c",
             "astro": "g_astro.c", "master": "g_master.c", "rhythm": "g_rhythm.c"}
# a [ui] prefix -> the puzzle type whose chapter shows it
PREFIX_TYPE = {"sf": "safe", "bd": "bird", "wt": "watch", "rd": "reeds", "mb": "musicbox", "ci": "cipher", "sw": "switches",
               "ex": "exchange", "rg": "rings", "sh": "shunting", "ph": "photo", "gh": "ghost", "rb": "robot", "ws": "robot"}


def collect():
    """every row: dict(where, kind, key, text, file, line, src, sec)"""
    rows = []

    def add(where, kind, key, text, file, line, src, sec=""):
        text = text.strip()
        if text: rows.append(dict(where=where, kind=kind, key=key, text=text, file=file, line=line, src=src, sec=sec))

    lines = (ROOT / "content/script.txt").read_text(encoding="utf-8").split("\n")
    sec, sec_name = None, ""
    for n, raw in enumerate(lines, 1):
        s = raw.split("#", 1)[0].rstrip() if not raw.lstrip().startswith(("in:", "out:")) else raw.rstrip()
        m = re.match(r"^\[(\w+)(?: (\w+))?\]", s)
        if m:
            sec, sec_name = m.group(1), m.group(2) or ""
            continue
        if not s.strip(): continue
        if sec == "ui":
            m = re.match(r"^(\w+)\s*=\s*(.*)$", s)
            if m:
                k = m.group(1)
                add(UI_GROUP.get(k.split("_")[0], "interface"), "message", k, m.group(2), "content/script.txt", n, "ui")
        elif sec == "chapter":
            m = re.match(r"^(in|out):\s*\w+\s*\|\s*\S*\s*\|\s*(.*)$", raw.strip())
            if m:
                add(sec_name, "story page " + ("before" if m.group(1) == "in" else "after"), sec_name, m.group(2), "content/script.txt", n,
                    "page_" + m.group(1), sec_name)
                continue
            m = re.match(r"^(\w+)\s*=\s*(.*)$", s)
            if m and m.group(1) in ("title", "help_title", "help", "controls", "footer", "word", "numeral", "done"):
                kind = {"title": "title", "help_title": "card heading", "help": "card text", "controls": "card controls", "footer": "footer",
                        "word": "plaque", "numeral": "numeral", "done": "finale line"}[m.group(1)]
                add(sec_name, kind, m.group(1), m.group(2), "content/script.txt", n, "chap_" + m.group(1), sec_name)
        elif sec == "credits":
            m = re.match(r"^(gold|text|neon):\s*(.*)$", s)
            if m: add("credits", "credits " + m.group(1), "credits", m.group(2), "content/script.txt", n, "credits")

    for f, what in (("content/lines.txt", "story line"), ("content/enoden.txt", "Enoden")):
        sec = ""
        for n, raw in enumerate((ROOT / f).read_text(encoding="utf-8").split("\n"), 1):
            s = raw.split("#", 1)[0].rstrip()
            m = re.match(r"^\[(station|leg) (\w+)\]", s)
            if m: sec = m.group(1) + " " + m.group(2); continue
            m = re.match(r"^(name|line)\s*=\s*(.*)$", s)
            if m: add(what, "station name" if m.group(1) == "name" else "line name", sec, m.group(2), f, n, "en" if what == "Enoden" else "line", sec)

    blk = ""
    for n, raw in enumerate((ROOT / "content/puzzles.txt").read_text(encoding="utf-8").split("\n"), 1):
        s = raw.split("#", 1)[0].rstrip()
        m = re.match(r"^\[(\w+)\]", s)
        if m: blk = m.group(1)
        m = re.match(r"^message\s*=\s*(.*)$", s)
        if m: add("driver's log", "cipher message", "message", m.group(1), "content/puzzles.txt", n, "message", blk)

    for f in sorted(SRC.glob("*.[ch]")):
        if f.name in SKIP_FILES or f.name not in NAME: continue
        for n, raw in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
            code = re.sub(r"/\*.*?\*/", "", raw)
            if "printf" in code or "#include" in code or "snprintf" in code: continue
            for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', code):
                t = m.group(1)
                if len(t) < 1 or not re.search(r"[A-Z]{2}|^[A-Z]$|[A-Z][a-z]", t) or "%" in t or "/" in t and len(t) > 12: continue
                if re.fullmatch(r"[ .:>+-]*", t): continue
                if re.fullmatch(r"[A-Z0-9]+_[A-Z0-9_]+", t): continue   # (settings in the environment, not words)
                add(NAME[f.name], "in the code", f.name, t, "firmware/src/" + f.name, n, "code", f.name)
    return rows


def blocks(path):
    """the [id] blocks of a content file, in order, comments and commented-out blocks dropped: [(id, {key: value})]"""
    out = []
    for raw in path.read_text(encoding="utf-8").split("\n"):
        s = raw.split("#", 1)[0].rstrip()
        m = re.match(r"^\[(\w+)(?: (\w+))?\]", s)
        if m: out.append((m.group(2) or m.group(1), {"_kind": m.group(1) if m.group(2) else ""})); continue
        m = re.match(r"^(\w+)\s*=\s*(.*)$", s)
        if m and out: out[-1][1][m.group(1)] = m.group(2).strip()
    return out


def shown(rows):
    """the rows the game still shows, each with its place in a playthrough: [(order, when, row)]"""
    chapters = [(cid, b) for cid, b in blocks(ROOT / "content/puzzles.txt") if cid != "global" and "type" in b]
    lines = blocks(ROOT / "content/lines.txt")
    legs = {lid: b for lid, b in lines if b["_kind"] == "leg"}
    stations = {sid: b for sid, b in lines if b["_kind"] == "station"}
    title = {r["sec"]: r["text"] for r in rows if r["src"] == "chap_title"}
    numeral = {r["sec"]: r["text"] for r in rows if r["src"] == "chap_numeral"}
    active = {"mo_main.c", "mo_ui.c", "mo_story.c", "mo_gfx.c", "mo_deco.c", "mo_audio.c", "g_travel.c"}
    for _, b in chapters:
        f = TYPE_FILE.get(b["type"])
        if f: active.add(f)
        if b["type"] == "travel" and legs.get(b.get("leg", ""), {}).get("ride"): active.add("g_rhythm.c")
    used = "".join((SRC / f).read_text(encoding="utf-8") for f in sorted(active) if (SRC / f).exists())
    used_t = set(re.findall(r"\bT_([A-Z0-9_]+)\b", used))

    # the stages, in play order: the title; each chapter (the credits after the heart); then the modes off the menu
    stage, label = {}, []
    def st(key, lab): stage[key] = len(label); label.append(lab)
    st("title", "The title screen")
    first_travel = first_ride = None
    by_type, unlocks, arrive, drives = {}, {}, {}, {}
    for cid, b in chapters:
        t = b["type"]
        if t == "travel":
            leg = legs.get(b.get("leg", ""), {})
            st(cid, f"{title.get(cid, cid)} ({stations.get(leg.get('from'), {}).get('name', '?')} to {stations.get(leg.get('to'), {}).get('name', '?')})")
            if leg.get("ride"): first_ride = first_ride or cid
            else: first_travel = first_travel or cid
            arrive.setdefault(leg.get("to"), cid); drives[b.get("leg")] = cid
        else:
            where = stations.get(b.get("station", ""), {}).get("name", "")
            st(cid, " ".join(x for x in (numeral.get(cid, ""), title.get(cid, cid)) if x) + (f" ({where})" if where else ""))
        by_type.setdefault(t, cid)
        for u in b.get("unlocks", "").split(): unlocks.setdefault(u, cid)
        if cid == "heart": st("credits", "The credits")
    st("enoden", "Off the title menu: the Enoden")
    st("endless", "Off the title menu: the endless line")
    st("dev", "Developer mode (hold FX + GLO)")
    first = chapters[1][0] if len(chapters) > 1 else chapters[0][0]        # (the first puzzle: its card shows the shared words)
    mapat = first                                                         # (the safe gives the map: shown after it)
    # where a story station first appears: the chapter that arrives there; the start, with the map
    for sid in stations:
        if sid not in arrive: arrive[sid] = mapat

    # slots inside a stage: 0 numeral, 1 title, 10 pages before, 20 card, 25 the card's shared words, 30 puzzle words
    # ([ui]), 40 puzzle words (code), 50 plaque, 60 pages after, 70 finale, 80 rewards, 85 what the reward adds to a
    # drive, 90 the blueprint, 100 the map and stations
    SLOT = {"chap_numeral": 0, "chap_title": 1, "page_in": 10, "chap_help_title": 20, "chap_help": 20, "chap_controls": 20, "chap_footer": 20,
            "chap_word": 50, "page_out": 60, "chap_done": 70}
    ctype = {cid: b["type"] for cid, b in chapters}
    rides = {cid for cid, b in chapters if b["type"] == "travel" and legs.get(b.get("leg", ""), {}).get("ride")}
    # the driving words each reward brings (they first show on the drive after it)
    TR_FEAT = [("horn", ("tr_horn_", "tr_no_horn")), ("whistle", ("tr_cue_whistle", "tr_whistle_ok", "tr_no_whistle")),
               ("call", ("tr_cue_check", "tr_check_ok", "tr_no_call", "tr_too_fast")),
               ("lights", ("tr_cue_dim", "tr_cue_bright", "tr_dimmed", "tr_glare", "tr_lights_low")),
               ("stopwatch", ("tr_sb_time", "tr_on_time", "tr_early", "tr_late")),
               ("synth", ("tr_zone_", "tr_music_", "tr_sb_zone", "tr_prep_listen", "tr_prep_copy", "tr_prep_again"))]
    seen_code = set()
    out = []
    for i, r in enumerate(rows):
        src, key, place = r["src"], r["key"], None
        if src.startswith(("chap_", "page_")):
            c = r["sec"]
            if src in ("chap_help_title", "chap_help", "chap_controls", "chap_footer") and ctype.get(c) == "travel"                     and c not in rides and c != first_travel: continue   # (a drive's card: only before the first drive)
            if c in stage: place = (c, SLOT[src])
        elif src == "credits": place = ("credits", 10)
        elif src == "message":
            if r["sec"] in stage: place = (r["sec"], 40)
        elif src == "line":
            kind, _, ident = r["sec"].partition(" ")
            if kind == "station": place = (arrive.get(ident, mapat), 100)
            else: place = (drives.get(ident, mapat), 2 if ident in drives else 100)
        elif src == "en":
            place = ("enoden", 40)
        elif src == "ui":
            if key.upper() not in used_t or key.startswith("wipe_"): continue   # (the hidden reset: in no list a player might read)
            p = key.split("_")[0]
            feat = next((f for f, pre in TR_FEAT if key.startswith(pre)), None)
            if p in ("title", "menu"): place = ("title", 30)
            elif p in ("play", "home", "help", "keep"): place = (first, 25)
            elif key.startswith("unlock_") and key[7:] in unlocks: place = (unlocks[key[7:]], 80)
            elif p == "unlock": place = (mapat, 100)
            elif p == "bp": place = (unlocks.get("key", first), 90)
            elif p == "map": place = (mapat, 100)
            elif p == "sig": place = (by_type.get("musicbox", first), 80)
            elif key.startswith("tr_voice_"): place = (unlocks.get("voice", first_travel), 85)
            elif key == "tr_inf_cue": place = ("to_heart" if "to_heart" in stage else first_travel, 30)
            elif feat and feat in unlocks: place = (unlocks[feat], 85)
            elif p == "tr": place = (first_travel, 30)
            elif p == "rh": place = (first_ride, 30)
            elif p == "loop": place = (chapters[[c for c, _ in chapters].index("to_heart") - 1][0] if "to_heart" in stage else mapat, 80)
            elif key in ("heart_arrive", "heart_sub"): place = ("to_heart" if "to_heart" in stage else "heart", 30)
            elif p == "heart": place = ("heart", 70)           # (the finale: the disc after the heart's pages)
            elif p == "en": place = ("enoden", 30)
            elif p == "el": place = ("endless", 30)
            elif p == "dev": place = ("dev", 30)
            elif p in PREFIX_TYPE and PREFIX_TYPE[p] in by_type: place = (by_type[PREFIX_TYPE[p]], 30)
            else: place = ("title", 40)
        elif src == "code":
            f = r["sec"]
            if f not in active or (f, r["text"]) in seen_code: continue   # (the same word twice in a file: once)
            seen_code.add((f, r["text"]))
            if f == "g_travel.c": place = (first_travel, 40)
            elif f == "g_rhythm.c": place = (first_ride, 40)
            elif f == "mo_story.c": place = (mapat, 100)
            elif f in ("mo_main.c", "mo_ui.c"): place = ("title", 50)
            else:
                t = next((t for t, ff in TYPE_FILE.items() if ff == f), None)
                if t in by_type: place = (by_type[t], 40)
        if place and place[0] in stage:
            out.append(((stage[place[0]], place[1], i), label[stage[place[0]]], r))
    out.sort(key=lambda x: x[0])
    return out


def write(name, head, data, what):
    out = ROOT / "docs" / name
    try:
        with open(out, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(head)
            for i, d in enumerate(data, 1): w.writerow([i] + d)
        print(f"-> docs/{name}: {len(data)} lines{what}")
    except PermissionError:
        print(f"!! docs/{name} is open in another program: close it and run this again")


def main():
    rows = collect()
    write("all_text.csv", ["no", "where", "kind", "key", "text", "file", "line"],
          [[r["where"], r["kind"], r["key"], r["text"], r["file"], r["line"]] for r in rows], "")
    write("shown_text.csv", ["no", "when", "where", "kind", "key", "text", "file", "line"],
          [[when, r["where"], r["kind"], r["key"], r["text"], r["file"], r["line"]] for _, when, r in shown(rows)], ", in playthrough order")


if __name__ == "__main__":
    main()
