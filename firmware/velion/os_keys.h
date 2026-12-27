// OS-aware symbols and shortcuts. Used only on the USB master.
#pragma once

enum os_keycodes {
    SYM_EXLM = SAFE_RANGE,
    SYM_AT,
    SYM_HASH,
    SYM_DLR,
    SYM_PERC,
    SYM_AMPR,
    SYM_PIPE,
    SYM_BSLS,
    SYM_TILD,
    SYM_CIRC,
    SYM_GRV,
    SYM_DQUO,
    SYM_QUOT,
    SYM_SCLN,
    SYM_COLN,
    SYM_ASTR,
    SYM_SLSH,
    SYM_PLUS,
    SYM_MINS,
    SYM_EQL,
    SYM_IEXL,
    SYM_IQUE,
    SYM_QUES,
    SYM_LABK,
    SYM_RABK,
    SYM_LPRN,
    SYM_RPRN,
    SYM_UNDS,
    SYM_LCBR,
    SYM_RCBR,
    SYM_LBRC,
    SYM_RBRC,
    SYM_DEG,
    OSK_LINE_START,
    OSK_LINE_END,
    OSK_WORD_LEFT,
    OSK_WORD_RIGHT,
    OSK_DOC_START,
    OSK_DOC_END,
    OSK_UNDO,
    OSK_CUT,
    OSK_COPY,
    OSK_PASTE,
    OSK_REDO,
    OSK_PLAIN,
    OSK_SHOT_AREA,
    OSK_SHOT_FULL,
    OSK_SHOT_TOOL,
    OSK_SHOT_CLIP,
    OSK_SEARCH,
    OSK_EMOJI,
    OSK_LOCK,
    OSK_MISSION,
    OSK_LAUNCH
};

// The Mac column preserves the ISO Latin American map verified on hardware.
// Windows and Linux share a PC column; Linux shortcut differences are below.
static const uint16_t PROGMEM os_keymap[][2] = {
    [SYM_EXLM - SYM_EXLM] = {S(KC_1), S(KC_1)},
    [SYM_AT - SYM_EXLM] = {A(KC_Q), ALGR(KC_Q)},
    [SYM_HASH - SYM_EXLM] = {S(KC_3), S(KC_3)},
    [SYM_DLR - SYM_EXLM] = {S(KC_4), S(KC_4)},
    [SYM_PERC - SYM_EXLM] = {S(KC_5), S(KC_5)},
    [SYM_AMPR - SYM_EXLM] = {S(KC_6), S(KC_6)},
    [SYM_PIPE - SYM_EXLM] = {KC_GRV, KC_GRV},
    [SYM_BSLS - SYM_EXLM] = {A(KC_MINS), ALGR(KC_MINS)},
    [SYM_TILD - SYM_EXLM] = {A(KC_SCLN), ALGR(KC_RBRC)},
    [SYM_CIRC - SYM_EXLM] = {S(A(KC_QUOT)), ALGR(KC_QUOT)},
    [SYM_GRV - SYM_EXLM] = {S(A(KC_GRV)), ALGR(KC_NUHS)},
    [SYM_DQUO - SYM_EXLM] = {S(KC_2), S(KC_2)},
    [SYM_QUOT - SYM_EXLM] = {KC_MINS, KC_MINS},
    [SYM_SCLN - SYM_EXLM] = {S(KC_COMM), S(KC_COMM)},
    [SYM_COLN - SYM_EXLM] = {S(KC_DOT), S(KC_DOT)},
    [SYM_ASTR - SYM_EXLM] = {S(KC_RBRC), S(KC_RBRC)},
    [SYM_SLSH - SYM_EXLM] = {S(KC_7), S(KC_7)},
    [SYM_PLUS - SYM_EXLM] = {KC_RBRC, KC_RBRC},
    [SYM_MINS - SYM_EXLM] = {KC_SLSH, KC_SLSH},
    [SYM_EQL - SYM_EXLM] = {S(KC_0), S(KC_0)},
    [SYM_IEXL - SYM_EXLM] = {A(KC_1), S(KC_EQL)},
    [SYM_IQUE - SYM_EXLM] = {KC_EQL, KC_EQL},
    [SYM_QUES - SYM_EXLM] = {S(KC_MINS), S(KC_MINS)},
    [SYM_LABK - SYM_EXLM] = {KC_NUBS, KC_NUBS},
    [SYM_RABK - SYM_EXLM] = {S(KC_NUBS), S(KC_NUBS)},
    [SYM_LPRN - SYM_EXLM] = {S(KC_8), S(KC_8)},
    [SYM_RPRN - SYM_EXLM] = {S(KC_9), S(KC_9)},
    [SYM_UNDS - SYM_EXLM] = {S(KC_SLSH), S(KC_SLSH)},
    [SYM_LCBR - SYM_EXLM] = {KC_QUOT, KC_QUOT},
    [SYM_RCBR - SYM_EXLM] = {KC_NUHS, KC_NUHS},
    [SYM_LBRC - SYM_EXLM] = {S(KC_QUOT), S(KC_QUOT)},
    [SYM_RBRC - SYM_EXLM] = {S(KC_NUHS), S(KC_NUHS)},
    [SYM_DEG - SYM_EXLM] = {S(KC_GRV), S(KC_GRV)},
    [OSK_LINE_START - SYM_EXLM] = {G(KC_LEFT), KC_HOME},
    [OSK_LINE_END - SYM_EXLM] = {G(KC_RGHT), KC_END},
    [OSK_WORD_LEFT - SYM_EXLM] = {A(KC_LEFT), C(KC_LEFT)},
    [OSK_WORD_RIGHT - SYM_EXLM] = {A(KC_RGHT), C(KC_RGHT)},
    [OSK_DOC_START - SYM_EXLM] = {G(KC_UP), C(KC_HOME)},
    [OSK_DOC_END - SYM_EXLM] = {G(KC_DOWN), C(KC_END)},
    [OSK_UNDO - SYM_EXLM] = {G(KC_Z), C(KC_Z)},
    [OSK_CUT - SYM_EXLM] = {G(KC_X), C(KC_X)},
    [OSK_COPY - SYM_EXLM] = {G(KC_C), C(KC_C)},
    [OSK_PASTE - SYM_EXLM] = {G(KC_V), C(KC_V)},
    [OSK_REDO - SYM_EXLM] = {S(G(KC_Z)), C(KC_Y)},
    [OSK_PLAIN - SYM_EXLM] = {S(A(G(KC_V))), C(S(KC_V))},
    [OSK_SHOT_AREA - SYM_EXLM] = {S(G(KC_4)), S(G(KC_S))},
    [OSK_SHOT_FULL - SYM_EXLM] = {S(G(KC_3)), KC_PSCR},
    [OSK_SHOT_TOOL - SYM_EXLM] = {S(G(KC_5)), S(G(KC_S))},
    [OSK_SHOT_CLIP - SYM_EXLM] = {C(S(G(KC_4))), S(G(KC_S))},
    [OSK_SEARCH - SYM_EXLM] = {G(KC_SPC), KC_LGUI},
    [OSK_EMOJI - SYM_EXLM] = {C(G(KC_SPC)), G(KC_DOT)},
    [OSK_LOCK - SYM_EXLM] = {C(G(KC_Q)), G(KC_L)},
    [OSK_MISSION - SYM_EXLM] = {KC_MCTL, G(KC_TAB)},
    [OSK_LAUNCH - SYM_EXLM] = {KC_LPAD, KC_LGUI},
};

static uint8_t os_key_host;
// Two bits per physical key retain the press-time OS even if detection changes
// while that key is held. This also supports simultaneous identical keycodes.
static uint8_t os_key_pressed[(MATRIX_ROWS * MATRIX_COLS + 3) / 4];

bool process_detected_host_os_user(os_variant_t os) {
    os_key_host = os == OS_WINDOWS ? 1 : os == OS_LINUX ? 2 : 0;
    keymap_config.swap_lctl_lgui = os_key_host != 0;
    keymap_config.swap_rctl_rgui = os_key_host != 0;
    return true;
}

static bool process_os_key(uint16_t keycode, bool pressed, uint8_t row, uint8_t col) {
    bool modifier = keycode == KC_LCTL || keycode == KC_LGUI || keycode == KC_RCTL || keycode == KC_RGUI;
    if (!modifier && (keycode < SYM_EXLM || keycode > OSK_LAUNCH)) return true;
    uint8_t position = row * MATRIX_COLS + col;
    uint8_t shift = (position & 3) * 2;
    uint8_t *slot = &os_key_pressed[position >> 2];
    uint8_t host = os_key_host;
    if (pressed) *slot = (*slot & ~(3 << shift)) | (host << shift);
    else host = (*slot >> shift) & 3;

    uint16_t code = keycode;
    if (modifier) {
        // Release uses the press-time OS even if detection changes while held.
        if (host) {
            switch (keycode) {
                case KC_LCTL: code = KC_LGUI; break;
                case KC_LGUI: code = KC_LCTL; break;
                case KC_RCTL: code = KC_RGUI; break;
                case KC_RGUI: code = KC_RCTL; break;
            }
        }
    } else {
        code = pgm_read_word(&os_keymap[keycode - SYM_EXLM][host != 0]);
        if (host == 2) {
            switch (keycode) {
                case OSK_REDO: code = C(S(KC_Z)); break;
                case OSK_SHOT_AREA: case OSK_SHOT_CLIP: code = S(KC_PSCR); break;
                case OSK_SHOT_TOOL: code = KC_PSCR; break;
                case OSK_EMOJI: code = C(KC_DOT); break;
                case OSK_MISSION: code = KC_LGUI; break;
            }
        }
    }
    // register_code16 sends the requested modifiers directly, without MAGIC.
    if (pressed) register_code16(code); else unregister_code16(code);
    return false;
}
