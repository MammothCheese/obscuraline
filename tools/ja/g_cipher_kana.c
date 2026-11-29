/* SPDX-License-Identifier: GPL-3.0-only */
/* Chapter VI: THE DRIVER'S LOG, in Japanese. Read a message enciphered on three sliding strips.
 *
 * The Japanese version of the cipher disk: 46 katakana (アイウエオ...ワヲン) will not fit round rings at 16 px, so the
 * alphabets are strips, a slide rule: the fixed plain strip on top, under it three paper strips, each slid by its own
 * amount. The message is a telegram (katakana, spaces between words, the voicing mark ゛ written apart, as old
 * Japanese telegrams were); its kana are enciphered in turn by strip I, II, III, I, II... (their colour says which).
 * Spaces and ゛ are kept, so a one-kana word is a foothold (ハ). Slide the strips with K1..K3 and the decoding shows
 * live underneath: when a strip sits right, every third kana falls into place, gold. The hidden shifts are kept
 * within 13 places either way of home, so no strip is further away than on the English disc. */

#define CI_KN 46
static const char *const KC_ABC = "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン";
static const uint16_t CI_COL[3] = {C_CYAN, C_ROSE, C_AMBER};
#define CI_MAX 24

static struct {
    uint32_t cp[CI_KN];                            /* the alphabet's code points */
    int16_t p[CI_MAX], c[CI_MAX];               /* plain and cipher index (-1 a space, -2 the voicing mark) */
    uint8_t w[CI_MAX];                          /* which strip enciphered it (255: kept) */
    int32_t n, key[3], turn[3], shown[3];       /* shown: the strips' drawn slide, Q8 */
    uint32_t solved_t;
} ci;

static void ci_put(char *b, uint32_t cp) { b[0] = (char)(0xE0 | cp >> 12); b[1] = (char)(0x80 | (cp >> 6 & 63)); b[2] = (char)(0x80 | (cp & 63)); b[3] = 0; }
static int32_t ci_dec(int32_t i) { int32_t w = ci.w[i]; return w == 255 ? ci.p[i] : ((ci.c[i] - ci.turn[w]) % CI_KN + CI_KN) % CI_KN; }
static void ci_enter(void)
{
    const char *s = KC_ABC, *msg;
    int32_t i, m = 0;
    for (i = 0; i < CI_KN && *s; i++) ci.cp[i] = u8_next(&s);
    msg = cur_ch->nstr ? cur_ch->str[rndn(cur_ch->nstr)] : "ア";
    for (i = 0; i < 3; i++) {                   /* 3..13 places, either way */
        int32_t k = 3 + (prm_pick(P_CIPHER_SHIFT_LO, P_CIPHER_SHIFT_HI) - 3) % 11;
        ci.key[i] = rndn(2) ? CI_KN - k : k; ci.turn[i] = 0; ci.shown[i] = 0;
    }
    ci.n = 0;
    for (s = msg; *s && ci.n < CI_MAX; ) {
        uint32_t cp = u8_next(&s);
        int16_t p = -1;
        if (cp == 0x309Bu) p = -2;
        else for (i = 0; i < CI_KN; i++) if (ci.cp[i] == cp) p = (int16_t)i;
        ci.p[ci.n] = p;
        if (p >= 0) { ci.w[ci.n] = (uint8_t)(m % 3); ci.c[ci.n] = (int16_t)((p + ci.key[m % 3]) % CI_KN); m++; }
        else { ci.w[ci.n] = 255; ci.c[ci.n] = p; }
        ci.n++;
    }
    ci.solved_t = 0;
}
static int ci_update(void)
{
    static const uint8_t KNB[3] = {ENC_KNOB1, ENC_KNOB2, ENC_KNOB3};
    int32_t i, all = 1;
    led_btn_mask = BIT(BTN_EDIT);
    for (i = 0; i < 3; i++) {
        int32_t e = in.enc[KNB[i]] + (i == 0 ? in.enc[ENC_SELECT] : 0);
        if (!e) continue;
        ci.turn[i] = ((ci.turn[i] + e) % CI_KN + CI_KN) % CI_KN;
        sfx_click(0, 26, (uint8_t)(70u + (uint32_t)i * 60u));
        sfx_tick(0, 96 - i * 5, 18, (uint8_t)(70u + (uint32_t)i * 60u), 0);
    }
    for (i = 0; i < ci.n; i++) if (ci.w[i] != 255 && ci_dec(i) != ci.p[i]) { all = 0; break; }
    if (all) {
        if (!ci.solved_t) ci.solved_t = fm1_ms;
        if (fm1_ms - ci.solved_t > 400u) return 1;
    } else ci.solved_t = 0;
    return 0;
}
static void ci_strip(int32_t y, int32_t sh_q8, uint16_t col, uint16_t face, const char *label, int lit)
{   /* a paper strip: 12 kana in view, slid by sh (Q8 places, eased), the reading window over the sixth */
    int32_t j, x0 = 30, base = sh_q8 >> 8, frac = (sh_q8 & 255) * 16 / 256;
    char b[4];
    g_rrect(4, y - 3, SW - 8, 22, 5, face);
    g_rframe(4, y - 3, SW - 8, 22, 5, 1, lit ? C_GOLD : mix565(C_NIGHT, col, 120));
    if (*label) g_text_c(16, y, &FONT_S, label, col);
    for (j = 0; j < 12; j++) {
        int32_t idx = ((j - 5 + base) % CI_KN + CI_KN) % CI_KN, x = x0 + j * 16 - frac;
        if (x < 26 || x > 214) continue;
        ci_put(b, ci.cp[idx]);
        g_text(x, y, &FONT_S, b, j == 5 && !frac ? (lit ? C_GOLD : C_CREAM) : mix565(face, col, 200));
    }
}
static void ci_draw(uint32_t won)
{
    {   /* a strip set right: its kana turn gold, and its key (C D E) lights */
        static const uint8_t WK[3] = {7, 9, 11};
        uint32_t w2;
        for (w2 = 0; w2 < 3u; w2++) { fm1_led_key_glow(KEY_LED(WK[w2]), 1); fm1_led_key(KEY_LED(WK[w2]), ci.turn[w2] == ci.key[w2]); }
    }
    int32_t i, x;
    char b[4];
    g_cab_wall(120, 102, 92);
    for (i = 0; i < 3; i++) {                   /* the strips ease to their slides */
        int32_t t = ci.turn[i] * 256, d = t - ci.shown[i];
        if (d > CI_KN / 2 * 256) d -= CI_KN * 256;
        if (d < -CI_KN / 2 * 256) d += CI_KN * 256;
        ci.shown[i] += d / 3 + (d > 0) - (d < 0);
        ci.shown[i] = ((ci.shown[i] % (CI_KN * 256)) + CI_KN * 256) % (CI_KN * 256);
    }
    /* the plain strip, fixed; the three strips under it: find a cipher kana on its strip, read the plain one above */
    g_rect_a(30 + 5 * 16 - 2, 28, 20, 128, C_CREAM, 40);
    ci_strip(32, 0, C_CREAM, RGB(16, 8, 36), "", 0);
    ci_strip(66, ci.shown[0], CI_COL[0], RGB(22, 12, 48), "I", ci.turn[0] == ci.key[0]);
    ci_strip(98, ci.shown[1], CI_COL[1], RGB(30, 14, 58), "II", ci.turn[1] == ci.key[1]);
    ci_strip(130, ci.shown[2], CI_COL[2], RGB(38, 18, 66), "III", ci.turn[2] == ci.key[2]);
    g_rframe(30 + 5 * 16 - 3, 26, 22, 130, 4, 1, C_ROSE);
    /* the telegram: enciphered (coloured by strip), deciphered under it */
    g_cab_panel(2, 164, SW - 4, 56, C_ROSE);
    x = SW / 2 - ci.n * 8;
    for (i = 0; i < ci.n; i++) {
        if (ci.p[i] == -1) continue;
        if (ci.p[i] == -2) { ci_put(b, 0x309Bu); g_text(x + i * 16, 170, &FONT_S, b, C_INK2); continue; }
        ci_put(b, ci.cp[ci.c[i]]);
        g_text(x + i * 16, 170, &FONT_S, b, mix565(C_LACQ, CI_COL[ci.w[i]], 190));
    }
    for (i = 0; i < ci.n; i++) {
        int32_t ok;
        if (ci.p[i] == -1) continue;
        if (ci.p[i] == -2) { ci_put(b, 0x309Bu); g_text(x + i * 16, 192, &FONT_S, b, won ? C_VERD : C_CREAM); continue; }
        ok = ci.turn[ci.w[i]] == ci.key[ci.w[i]];
        ci_put(b, ci.cp[ci_dec(i)]);
        g_text(x + i * 16, 192, &FONT_S, b, won ? C_VERD : ok ? C_GOLD : C_CREAM);
        g_rect(x + i * 16 + 1, 210, 14, ok ? 2 : 1, CI_COL[ci.w[i]]);
    }
}
static void ci_leave(void) { ui_keys_clear(); }
static const game_t G_CIPHER = {BIT(BTN_EDIT), 1800, ci_enter, ci_update, ci_draw, ci_leave};
