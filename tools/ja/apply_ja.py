#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Turn this checkout into OBSCURA LINE in Japanese, with the parts no player can reach taken out.

    python tools/ja/apply_ja.py        (once, on a clean checkout; Windows or Linux, needs Pillow)

It changes the checkout in place, so run it on a copy: the release workflow copies the tree, runs this, and builds
obscura-ja-X.Y.fwsc beside the English obscura-X.Y.fwsc (build.sh --release X.Y-ja, renamed to sort after it).

What it does:
  1. tools/ja/ja_table.json: English -> Japanese for every line the game shows (tools/ja/ja_lines.py, keyed by
     docs/shown_text.csv). tools/content.py reads it: every string it writes into firmware/gen/mo_content.h goes
     through the table, so content/*.txt stay in English and the build makes the Japanese.
  2. The words written in the firmware's own code (shown_text.csv "in the code"), replaced where they stand.
  3. The text routines taught UTF-8: Japanese glyphs beside the Latin font, 16 px (GNU Unifont JP) for labels and
     24 px (PixelMplus 12, doubled) for the story, the help cards and the cab's cues; Japanese line breaking; the
     Deco titles draw Japanese too; buffers made room for 3-byte characters.
  4. The driver's log: the kana cipher (tools/ja/g_cipher_kana.c) in place of the Latin disc.
  5. Unreachable parts out: the workshop (no way in: ws_open was never called), the puzzles no chapter plays (their
     game tables no longer referenced, so the linker drops their code), and the backgrounds only they drew.
  6. firmware/gen/ja_font.h: the glyphs of every Japanese character used, at both sizes.
"""
import csv, json, os, re, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC, GEN = ROOT / "firmware" / "src", ROOT / "firmware" / "gen"
sys.path.insert(0, str(HERE))
from ja_lines import JA

UNUSED_IDS = set(range(441, 459))                 # the workshop's lines (shown_text order): nothing to translate
TELEGRAM = {247: "トケイ カ゛ オクレル", 248: "トキ ハ トマツタ", 249: "トキ ハ メク゛ル", 250: "シンソ゛ウ ハ ウツ", 251: "ヨル ハ フケタ"}   # the cipher's messages, as telegrams
OVERRIDE = {                                      # what the playthrough showed: names that are also labels, lines too wide for their bar
    140: "海辺の路面電車", 141: "祭りの電車",       # (the rides' names on the map, and their songs)
    35: "ノブ 回す  SEL 決定  PLAY 開く", 202: "ノブ 列  鍵盤 ピン  REC 歌う", 220: "PLAY聞く  RECやり直し  SEL決定",
    369: "K1-K4 露光 ピント コン 現像", 347: "K1 K2  SEL 引出  FX 押込",
    36: "PLAY：次へ", 6: "エンドレス",          # ("PLAY: On" is "on to the next page"; the endless entry beside its NEW tag)
    90: "PLAYで開通した路線を\n地図から運転できます。", 223: "鍵盤で合わせて弾く。\n間奏で拍に合えば+5",
    184: "キツネ注意：警笛 REC", 185: "人影注意：警笛 REC", 187: "シカ注意：警笛 REC",
}
EXTRA = {                                         # shown, but not in docs/shown_text.csv
    "Drive on. Stop on the marker.": "そのまま運転。\n停止位置で停車。",
    "RESET EVERYTHING?": "すべて消去する？", "Every save, back to new": "セーブをすべて初期化", "PLAY reset  HOME no": "PLAY 消去  HOME やめる",
    "LOW BATTERY": "電池残量低下", "BATT ----": "BATT ----",   # (the developer readout stays Latin: its digits go in by position)
}


def rd(p): return Path(p).read_text(encoding="utf-8")
def wr(p, s): Path(p).write_text(s, encoding="utf-8", newline="\n")


def patch(name, pairs, base=SRC):
    p = base / name
    t = rd(p)
    for a, b in pairs:
        assert t.count(a) == 1, (name, t.count(a), a[:70])
        t = t.replace(a, b)
    wr(p, t)


# ---------------------------------------------------------------- 1. the table
import subprocess
subprocess.run([sys.executable, str(ROOT / "tools" / "text_export.py")], check=True)   # (where each word stands now)
rows = list(csv.DictReader(open(ROOT / "docs" / "shown_text.csv", encoding="utf-8-sig")))
order = {}                                        # (ja_lines.py's keys: the order of tools/ja/ja_keys.csv, the list it was written from)
for r in csv.DictReader(open(HERE / "ja_keys.csv", encoding="utf-8-sig")):
    order.setdefault(r["text"], len(order) + 1)
assert {r["text"] for r in rows} - set(EXTRA) == set(order), "the game's words changed since the translation"   # (new words: in EXTRA)
assert len(order) == len(JA)
table = {}
for text, u in order.items():
    if u in UNUSED_IDS: continue
    ja = OVERRIDE.get(u, TELEGRAM.get(u, JA[u]))
    if ja != text: table[text] = ja
table.update(EXTRA)
wr(HERE / "ja_table.json", json.dumps(table, ensure_ascii=False, indent=0))
print(len(table), "lines translated")

# content.py: every string through the table; the puzzles no chapter plays left out of the game table
patch("content.py", [
    ("def cstr(s):\n    return '\"' + s.replace(\"\\\\\", \"\\\\\\\\\").replace('\"', '\\\\\"') + '\"'",
     "_JA = json.loads((Path(__file__).resolve().parent / \"ja\" / \"ja_table.json\").read_text(encoding=\"utf-8\"))   # (the Japanese version)\n\n\n"
     "def cstr(s):\n    s = _JA.get(s, s)\n    return '\"' + s.replace(\"\\\\\", \"\\\\\\\\\").replace('\"', '\\\\\"').replace(\"\\n\", \"\\\\n\") + '\"'"),
    ("    o.append(\"#define MECH_GAMES {\" + \", \".join((\"&\" + TYPES[t][\"c\"]) if TYPES[t][\"c\"] else \"0\" for t in tlist) + \"}\")",
     "    played = {ch[\"type\"] for ch in chapters} | {\"rhythm\"}   # (only the puzzles a chapter plays, and the rides' rhythm game: the rest are never linked)\n"
     "    o.append(\"#define MECH_GAMES {\" + \", \".join((\"&\" + TYPES[t][\"c\"]) if TYPES[t][\"c\"] and t in played else \"0\" for t in tlist) + \"}\")"),
], base=ROOT / "tools")
patch("content.py", [("import re, sys\n", "import json, re, sys\n")], base=ROOT / "tools")
# the workshop: no way in, so its chapter goes (HAVE_WORKSHOP 0)
s = rd(ROOT / "content" / "script.txt")
i0 = s.index("[chapter workshop]")
i1 = s.index("# ----", i0)
wr(ROOT / "content" / "script.txt", s[:i0] + s[i1:])
s = rd(ROOT / "content" / "puzzles.txt")
i0 = s.index("[workshop]")
i1 = s.index("\n\n", i0)
wr(ROOT / "content" / "puzzles.txt", s[:i0] + s[i1 + 2:])

# ---------------------------------------------------------------- 2. the words in the code, where they stand
SKIP_FILES = {"g_cipher.c", "g_robot.c"}          # (the cipher is replaced; the robots are unreachable)
SPECIAL = {("g_exchange.c", "OF"): ('" OF "', '"/"')}
by_file = {}
for r in rows:
    if r["kind"] != "in the code": continue
    f = Path(r["file"]).name
    if f in SKIP_FILES or order.get(r["text"]) in UNUSED_IDS: continue
    if f == "g_exchange.c" and r["text"] != "OF": continue   # (the board's station codes stay in Latin capitals: kana would not fit the jacks)
    by_file.setdefault(f, []).append((int(r["line"]), r["text"]))
for f, items in by_file.items():
    lines = rd(SRC / f).split("\n")
    for ln, text in items:
        ja = table.get(text)
        if not ja: continue
        L = lines[ln - 1]
        if (f, text) in SPECIAL:
            a, b = SPECIAL[(f, text)]
            assert a in L, (f, ln, a); L = L.replace(a, b)
        else:
            lits = re.findall(r'"((?:[^"\\]|\\.)*)"', L)
            hit = [x for x in lits if x.strip() == text]
            assert hit, (f, ln, text, L)
            for x in set(hit):
                L = L.replace('"%s"' % x, '"%s"' % x.replace(text, ja))
        lines[ln - 1] = L
    wr(SRC / f, "\n".join(lines))

# ---------------------------------------------------------------- 3. the text routines
HELP = r'''
#include "ja_font.h"
/* ---- Japanese: UTF-8 in, full-width glyphs from ja_font.h beside the Latin font; 16 px (Unifont JP), or 24 px
 * (PixelMplus 12 doubled) while ja_big is set: the story, the help cards, the cab's cues */
static uint32_t u8_next(const char **ps)
{
    const uint8_t *s = (const uint8_t *)*ps; uint32_t c = s[0], n = 0;
    if (c < 0x80u) n = 0; else if ((c & 0xE0u) == 0xC0u) { c &= 0x1Fu; n = 1; } else if ((c & 0xF0u) == 0xE0u) { c &= 0x0Fu; n = 2; } else { c &= 0x07u; n = 3; }
    *ps += 1;
    while (n-- && (**ps & 0xC0) == 0x80) { c = (c << 6) | ((uint8_t)**ps & 0x3Fu); *ps += 1; }
    return c;
}
static int ja_big;
static int ja_find(uint32_t cp) { int lo = 0, hi = JA_N - 1; while (lo <= hi) { int m = (lo + hi) / 2; if (JA_CP[m] == cp) return m; if (JA_CP[m] < cp) lo = m + 1; else hi = m - 1; } return -1; }
static int32_t ch_adv(const felucca_font_t *f, uint32_t cp)
{
    if (cp < 0x80u) return f->adv[glyph(f, cp)];
    return (f->h >= 32u ? 2 : 1) * (ja_big ? 24 : 16);
}
/* a Japanese glyph at the pen, scaled with the font; plot(X_, Y_) per lit pixel (the large ones sit 4 px up, so the
 * Latin beside them is centred on them) */
#define JA_DRAW(f, cp, x, y, PLOT) do { int gi_ = ja_find(cp); int sc_ = ((f)->h >= 32u ? 2 : 1) * (ja_big ? 2 : 1), n_ = ja_big ? 12 : 16; \
    if (gi_ >= 0) { int r_, c_, a_, b_; for (r_ = 0; r_ < n_; r_++) { uint32_t row_ = ja_big ? (uint32_t)JA_BM12[gi_][r_] << 4 : JA_BM[gi_][r_]; \
        for (c_ = 0; c_ < n_; c_++) if (row_ >> (15 - c_) & 1u) \
        for (a_ = 0; a_ < sc_; a_++) for (b_ = 0; b_ < sc_; b_++) { int32_t X_ = (x) + c_ * sc_ + b_, Y_ = (y) + r_ * sc_ + a_ - (ja_big ? 4 : 0); PLOT; } } } } while (0)
'''
patch("gfx.c", [
    ("/* text, alpha-blended onto black with colour c; returns the end x */", HELP + "/* text, alpha-blended onto black with colour c; returns the end x */"),
    ("""    for (; *s; s++) {
        uint32_t gi = glyph(f, (uint8_t)*s), gx, gy, w, bpr;
        const uint8_t *gd;
        w = f->bw[gi];""", """    while (*s) {
        uint32_t cp = u8_next(&s), gi, gx, gy, w, bpr;
        const uint8_t *gd;
        if (cp >= 0x80u) { JA_DRAW(f, cp, x, y, cv_pset(X_, Y_, ramp[15])); x += ch_adv(f, cp); continue; }
        gi = glyph(f, cp);
        w = f->bw[gi];"""),
    ("""    for (; *s; s++)
        w += f->adv[glyph(f, (uint8_t)*s)];""", """    while (*s) w += ch_adv(f, u8_next(&s));"""),
])
m = rd(SRC / "mo_gfx.c")
a = """    for (; *s; s++) {
        uint32_t gi = glyph(f, (uint8_t)*s), gx, gy, w = f->bw[gi], bpr = (w + 1u) / 2u;
        const uint8_t *gd = f->data + f->off[gi];
        if (*s == '\\n') continue;"""
assert m.count(a) == 1, "g_text"
m = m.replace(a, """    while (*s) {
        uint32_t cp = u8_next(&s), gi, gx, gy, w, bpr;
        const uint8_t *gd;
        if (cp == '\\n') continue;
        if (cp >= 0x80u) { JA_DRAW(f, cp, x, y, px_blend(X_, Y_, c, 256u)); x += ch_adv(f, cp); continue; }
        gi = glyph(f, cp); w = f->bw[gi]; bpr = (w + 1u) / 2u; gd = f->data + f->off[gi];""")
i0, i1 = m.index("static int32_t g_text_wrap("), m.index("static void fmt_u(")
m = m[:i0] + r'''static int ja_nobreak_before(uint32_t c) { return c == 0x3001u || c == 0x3002u || c == 0x300Du || c == 0xFF01u || c == 0xFF1Fu || c == 0x2026u || c == 0x30FCu || c == 0xFF09u || c == 0xFF1Au || c == 0x309Bu; }
static int32_t g_text_wrap(int32_t x, int32_t y, int32_t w, int32_t lh, const felucca_font_t *f, const char *s,
                           int32_t nshow, uint16_t c)
{   /* by pixels: breaking at spaces, at \n, and between Japanese characters (never before 、。」 or after 「) */
    char line[192];
    int32_t lines = 0, shown = 0;
    { const char *q = s; while (*q) if ((uint8_t)*q++ >= 0x80u) { { int32_t m_ = ja_big ? 24 : 15; if (lh < m_) lh = m_; } break; } }   /* (Japanese: 15 px lines, 24 for the large text) */
    while (*s) {
        const char *p = s, *brk = 0;
        int32_t px = 0;
        uint32_t prev = 0;
        while (*p && *p != '\n') {
            const char *q = p; uint32_t cp = u8_next(&q); int32_t a = ch_adv(f, cp);
            if (px + a > w && p > s) break;
            if (cp == ' ') brk = p;
            else if ((cp >= 0x80u || prev >= 0x80u) && p > s && !ja_nobreak_before(cp) && prev != 0x300Cu) brk = p;
            px += a; prev = cp; p = q;
        }
        if (*p && *p != '\n' && brk && brk > s) p = brk;
        {
            int32_t n = (int32_t)(p - s), k;
            if (n > (int32_t)sizeof line - 1) n = (int32_t)sizeof line - 1;
            for (k = 0; k < n; k++) line[k] = s[k];
            line[n] = 0;
            if (nshow >= 0) {
                if (shown >= nshow) break;
                if (shown + n > nshow) { k = nshow - shown; while (k > 0 && ((uint8_t)line[k] & 0xC0u) == 0x80u) k--; line[k] = 0; }   /* (whole characters only) */
            }
            g_text(x, y + lines * lh, f, line, c);
            shown += n; lines++; s += n;
        }
        while (*s == ' ') s++, shown++;
        if (*s == '\n') s++, shown++;
    }
    return lines;
}
''' + m[i1:]
wr(SRC / "mo_gfx.c", m)
patch("mo_ui.c", [
    ("    char tok[32];", "    char tok[96];"),
    ("    for (p = txt; *p; p++) w += 8;", "    w = text_w(&FONT_S, txt);"),
    ("        if (n < 31) tok[n++] = *p;", "        if (n < 95) tok[n++] = *p;"),
    # the header: a long title cut by width, whole characters
    ("    if (x + tw > SW - 4) { t[(SW - 4 - x) / 8] = 0; }",
     "    while (x + text_w(&FONT_S, t) > SW - 4 && *t) { char *e = t; while (*e) e++; do e--; while (e > t && ((uint8_t)*e & 0xC0u) == 0x80u); *e = 0; }"),
    # the help card: the instructions 24 px, the controls tighter under them, room for Japanese in each
    ("    g_text_wrap(x + 12, y + 32, w - 24, 16, &FONT_S, text, -1, ut.cream);",
     """    {   /* the instructions: 24 px, unless with this many controls they would not fit above them (then 16 px) */
        const char *q = ctrl; int32_t nc = 0, nl = 1;
        if (q && *q) { nc = 1; while (*q) { if (q[0] == ' ' && q[1] == ' ') { nc++; while (*q == ' ') q++; } else q++; } }
        for (q = text; *q; q++) if (*q == '\\n') nl++;
        ja_big = nl * 24 <= h - 69 - nc * 14;
        g_text_wrap(x + 10, y + (ja_big ? 35 : 32), w - 20, ja_big ? 24 : 15, &FONT_S, text, -1, ut.cream); ja_big = 0;
    }"""),
    ("    cy = y + h - 30 - n * 15;", "    cy = y + h - 30 - n * 14;"),
    ("ry = cy + i * 15;", "ry = cy + i * 14;"),
    ("&& k < 23u)", "&& k < 71u)"), ("&& m < 23u)", "&& m < 71u)"),
])
# the story: a shorter picture window, three 24 px lines under it; the typewriter at a Japanese pace
patch("mo_story.c", [
    ("#define STORY_WB 168 ", "#define STORY_WB 136 "),
    ("        g_text_wrap(14, STORY_WB + 10, 212, 14, &FONT_S, pg->text, shown, RGB(255, 80, 100));",
     "        ja_big = 1; g_text_wrap(12, STORY_WB + 13, 216, 24, &FONT_S, pg->text, shown, RGB(255, 80, 100)); ja_big = 0;"),
    ("    g_text_wrap(14, STORY_WB + 7, 212, 14, &FONT_S, pg->text, shown, pg->robot ? C_CYAN : C_CREAM);",
     "    ja_big = 1; g_text_wrap(12, STORY_WB + 12, 216, 24, &FONT_S, pg->text, shown, pg->robot ? C_CYAN : C_CREAM); ja_big = 0;"),
])
t = rd(SRC / "mo_main.c")
assert t.count(") / 28u") == 2, t.count(") / 28u")
t = t.replace(") / 28u", ") / 10u")          # (a byte every 10 ms: a Japanese character every 30 ms)
t = t.replace("ci.turn[b] += ((ci.key[b] - ci.turn[b] + 26) % 26) <= 13 ? 1 : -1; ci.turn[b] = (ci.turn[b] + 26) % 26;",
              "ci.turn[b] += ((ci.key[b] - ci.turn[b] + 46) % 46) <= 23 ? 1 : -1; ci.turn[b] = (ci.turn[b] + 46) % 46;")
assert "+ 46) % 46) <= 23" in t
wr(SRC / "mo_main.c", t)
# the cab: the cue 24 px in a taller box
patch("g_travel.c", [
    ("""            tw = text_w(&FONT_S, t);
            g_rrect(SW / 2 - tw / 2 - 8, CAB_WY + 30, tw + 16, 18, 5, ut.panel);
            g_rframe(SW / 2 - tw / 2 - 8, CAB_WY + 30, tw + 16, 18, 5, 1, tr.cue == TC_BRIGHT ? ut.cyan_d : ut.rose);
            if ((fm1_ms / 300u) & 1u || tr.cue == TC_BRIGHT) g_text_c(SW / 2, CAB_WY + 31, &FONT_S, t, tr.cue == TC_BRIGHT ? ut.cyan : C_AMBER);""",
     """            ja_big = 1;
            tw = text_w(&FONT_S, t);
            g_rrect(SW / 2 - tw / 2 - 8, CAB_WY + 30, tw + 16, 28, 6, ut.panel);
            g_rframe(SW / 2 - tw / 2 - 8, CAB_WY + 30, tw + 16, 28, 6, 1, tr.cue == TC_BRIGHT ? ut.cyan_d : ut.rose);
            if ((fm1_ms / 300u) & 1u || tr.cue == TC_BRIGHT) g_text_c(SW / 2, CAB_WY + 37, &FONT_S, t, tr.cue == TC_BRIGHT ? ut.cyan : C_AMBER);
            ja_big = 0;"""),
])
# the ghost signal: the static a whole character at a time (never half a character), the lines broken by width
GH_OLD = rd(SRC / "g_ghost.c")
i0 = GH_OLD.index("        {   /* the words: through the noise, letter by letter as it clears */")
i1 = GH_OLD.index("            (void)x;\n        }\n", i0) + len("            (void)x;\n        }\n")
wr(SRC / "g_ghost.c", GH_OLD[:i0] + r'''        {   /* the words: through the noise, a character at a time as it clears; two lines, broken by width */
            static const char *const ST[8] = {"ヰ", "ヱ", "ヲ", "＃", "＊", "％", "？", "・"};
            const char *q = m;
            uint32_t i = 0;
            int32_t lx = 0, ln = 0;
            char *o = b, *l2 = 0;
            uint16_t col = cl >= 256 ? C_CREAM : C_INK2;
            while (*q && ln < 2) {
                const char *q0 = q;
                uint32_t cp = u8_next(&q), h = th32(i * 2654435761u + fm1_ms / 120u + c);
                int32_t a = ch_adv(&FONT_S, cp);
                if (lx + a > 222) { *o++ = 0; ln++; if (ln >= 2) break; l2 = o; lx = 0; if (cp == ' ') { i++; continue; } }
                if (cp != ' ' && (int32_t)(h & 255u) >= cl) {   /* (static over it: a stray kana or sign, a stray letter) */
                    if (cp >= 0x80u) { const char *s2 = ST[(h >> 8) & 7u]; while (*s2) *o++ = *s2++; }
                    else *o++ = (char)('!' + (h >> 8) % 30u);
                } else while (q0 < q) *o++ = *q0++;
                lx += a; i++;
            }
            *o = 0;
            g_text(9, y + 13, &FONT_S, b, col);
            if (l2) g_text(9, y + 28, &FONT_S, l2, col);
            (void)x;
        }
''' + GH_OLD[i1:])
# the blueprint's labels, the ride's lines, the map's panel: a pixel or two more between lines of 16 px glyphs
patch("mo_story.c", [
    ("            g_text_c(cx, by + 1, &FONT_S, bp_name(q->bit), h ? C_GOLD : C_CREAM);\n            g_text_c(cx, by + 15, &FONT_S, q->ctl, C_ROSE);",
     "            g_text_c(cx, by, &FONT_S, bp_name(q->bit), h ? C_GOLD : C_CREAM);\n            g_text_c(cx, by + 14, &FONT_S, q->ctl, C_ROSE);"),
])
t = rd(SRC / "mo_story.c")
assert t.count(", 189, &FONT_S") == 3 and t.count(", 204, &FONT_S") == 4, (t.count(", 189, &FONT_S"), t.count(", 204, &FONT_S"))
wr(SRC / "mo_story.c", t.replace(", 189, &FONT_S", ", 187, &FONT_S").replace(", 204, &FONT_S", ", 203, &FONT_S"))
patch("g_rhythm.c", [("        g_text(78, y0 + 26, &FONT_S, b, ut.ink2);", "        g_text(78, y0 + 24, &FONT_S, b, ut.ink2);")])
# the Deco titles (plaques, the loop, the heart, credits): Japanese drawn from the bitmaps, sized to the capitals
patch("mo_deco.c", [
    ("""static int32_t deco_w(const char *s, int32_t h)  /* px */
{
    int32_t w = 0;
    for (; *s; s++) w += deco_adv16(*s, h);""",
     """static int32_t deco_ja_adv(int32_t h) { return h <= 16 ? 16 : 12 * ((h + 6) / 12); }   /* a Japanese character among the capitals */
static void deco_ja(int32_t x, int32_t y, int32_t h, uint32_t cp, uint16_t c)
{   /* up to 16 px capitals: the 16 px glyph; taller: the 12 px one, scaled by whole pixels; centred on the capitals */
    int gi = ja_find(cp), n = h <= 16 ? 16 : 12, sc = h <= 16 ? 1 : (h + 6) / 12, r, k;
    int32_t oy = y + (h - n * sc) / 2;
    if (gi < 0) return;
    for (r = 0; r < n; r++) {
        uint32_t row = h <= 16 ? JA_BM[gi][r] : (uint32_t)JA_BM12[gi][r] << 4;
        for (k = 0; k < n; k++) if (row >> (15 - k) & 1u) g_rect(x + k * sc, oy + r * sc, sc, sc, c);
    }
}
static int32_t deco_w(const char *s, int32_t h)  /* px */
{
    int32_t w = 0;
    while (*s) { uint32_t cp = u8_next(&s); w += cp >= 0x80u ? deco_ja_adv(h) * 16 + h * 16 * 24 / 100 : deco_adv16((char)cp, h); }"""),
    ("""    int32_t x16 = x * 16, st = deco_st16(h);
    for (; *s; s++) {
        const uint8_t *g = deco_glyph(*s);
        int32_t ox = x16 + (deco_narrow(*s) ? st / 2 : 0), px0 = -1, py0 = 0;""",
     """    int32_t x16 = x * 16, st = deco_st16(h);
    while (*s) {
        uint32_t cp = u8_next(&s);
        char ch = (char)cp;
        const uint8_t *g;
        int32_t ox, px0 = -1, py0 = 0;
        if (cp >= 0x80u) { deco_ja(x16 / 16, y, h, cp, c); x16 += deco_ja_adv(h) * 16 + h * 16 * 24 / 100; continue; }
        g = deco_glyph(ch);
        ox = x16 + (deco_narrow(ch) ? st / 2 : 0);"""),
    ("""        x16 += deco_adv16(*s, h);
    }
    return x16 / 16;""", """        x16 += deco_adv16(ch, h);
    }
    return x16 / 16;"""),
])
# room for 3-byte characters: the text buffers three times the size
for f in sorted(list(SRC.glob("g_*.c")) + list(SRC.glob("mo_*.c"))):
    t = rd(f)
    t2 = re.sub(r"\bchar (\w+)\[(\d+)\]", lambda mm: "char %s[%d]" % (mm.group(1), int(mm.group(2)) * 3) if 8 <= int(mm.group(2)) <= 64 else mm.group(0), t)
    if t2 != t: wr(f, t2)

# the host text test: no workshop card to measure any more (its other checks count bytes as English letters)
patch("text_fit.c", [('    card("workshop", WORKSHOP_CH.help_title, WORKSHOP_CH.help, WORKSHOP_CH.ctrl);\n', "")], base=ROOT / "tests")

# ---------------------------------------------------------------- 4. the kana cipher
wr(SRC / "g_cipher.c", rd(HERE / "g_cipher_kana.c"))

# ---------------------------------------------------------------- 5. the backgrounds only unreachable parts drew
art = rd(GEN / "mo_art.h")
for bg in ("BG_ESC", "BG_GEARS", "BG_MBOX", "BG_BIRD", "BG_ART_WORKSHOP"):
    art, n = re.subn(r"static const uint8_t %s_LZ\[\d+\] = \{.*?\};" % bg, "static const uint8_t %s_LZ[1] = {0};   /* (not in the Japanese version: unreachable) */" % bg, art, flags=re.S)
    assert n == 1, bg
    art, n = re.subn(r"\{%s_PAL, %s_LZ, \d+u," % (bg, bg), "{%s_PAL, %s_LZ, 1u," % (bg, bg), art)
    assert n == 1, bg
wr(GEN / "mo_art.h", art)

# ---------------------------------------------------------------- 6. the glyphs
used = set()
for v in table.values(): used |= {ch for ch in v if ord(ch) > 127}
for f in SRC.glob("*.c"): used |= {ch for ch in rd(f) if 0x3000 <= ord(ch) <= 0xFFEF or 0x2000 <= ord(ch) <= 0x2BFF}
used = sorted(used)
f16 = ImageFont.truetype(str(HERE / "fonts" / "unifont_jp.otf"), 16)
f12 = ImageFont.truetype(str(HERE / "fonts" / "PixelMplus12-Regular.ttf"), 12)
def rows_of(font, n):
    out = []
    for ch in used:
        im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im); d.fontmode = "1"; d.text((0, 0), ch, font=font, fill=255)
        px = im.load()
        out.append([sum(1 << (n - 1 - x) for x in range(n) if px[x, y] > 127) for y in range(n)])
    return out
r16, r12 = rows_of(f16, 16), rows_of(f12, 12)
with open(GEN / "ja_font.h", "w", encoding="utf-8", newline="\n") as o:
    o.write("/* generated by tools/ja/apply_ja.py: the Japanese characters the game uses, 1 bit a pixel.\n"
            " * JA_BM: GNU Unifont JP 16 x 16 (SIL OFL 1.1, or GPL 2+ with the font embedding exception).\n"
            " * JA_BM12: PixelMplus 12, 12 x 12 (M+ FONTS PROJECT, free licence, tools/ja/fonts/PixelMplus_LICENSE.txt), drawn doubled. */\n")
    o.write("#define JA_N %d\nstatic const uint16_t JA_CP[JA_N] = {%s};\n" % (len(used), ", ".join("0x%04X" % ord(ch) for ch in used)))
    o.write("static const uint16_t JA_BM[JA_N][16] = {\n%s\n};\n" % ",\n".join("    {" + ", ".join("0x%04X" % x for x in rw) + "}" for rw in r16))
    o.write("static const uint16_t JA_BM12[JA_N][12] = {\n%s\n};\n" % ",\n".join("    {" + ", ".join("0x%03X" % x for x in rw) + "}" for rw in r12))
print(len(used), "Japanese characters,", len(used) * (2 + 32 + 24), "bytes of glyphs")
