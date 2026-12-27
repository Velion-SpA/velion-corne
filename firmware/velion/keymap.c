#include QMK_KEYBOARD_H
#include "velion_anim.h"

// macOS Latin American is not QMK's Windows Latin American layout. The macOS
// keyboard type of this Corne must be ISO (with ANSI there is no key for < >).
// Verified on hardware with ISO: KC_GRV types | (shift °), KC_NUBS types < (shift >).
#define MAC_EXLM S(KC_1)
#define MAC_AT A(KC_Q)
#define MAC_HASH S(KC_3)
#define MAC_DLR S(KC_4)
#define MAC_PERC S(KC_5)
#define MAC_AMPR S(KC_6)
#define MAC_PIPE KC_GRV
#define MAC_BSLS A(KC_MINS)
#define MAC_TILD A(KC_SCLN)
#define MAC_CIRC S(A(KC_QUOT))
#define MAC_GRV S(A(KC_GRV))
#define MAC_DQUO S(KC_2)
#define MAC_QUOT KC_MINS
#define MAC_SCLN S(KC_COMM)
#define MAC_COLN S(KC_DOT)
#define MAC_ASTR S(KC_RBRC)
#define MAC_SLSH S(KC_7)
#define MAC_PLUS KC_RBRC
#define MAC_MINS KC_SLSH
#define MAC_EQL S(KC_0)
#define MAC_IEXL A(KC_1)
#define MAC_IQUE KC_EQL
#define MAC_QUES S(KC_MINS)
#define MAC_LABK KC_NUBS
#define MAC_RABK S(KC_NUBS)
#define MAC_LPRN S(KC_8)
#define MAC_RPRN S(KC_9)
#define MAC_UNDS S(KC_SLSH)
#define MAC_LCBR KC_QUOT
#define MAC_RCBR KC_NUHS
#define MAC_LBRC S(KC_QUOT)
#define MAC_RBRC S(KC_NUHS)
#define MAC_DEG S(KC_GRV)

#define TH_LEFT LT(4, KC_F13)
#define TH_RIGHT LT(5, KC_F14)

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [0] = LAYOUT(
        KC_TAB,  KC_Q, KC_W, KC_E, KC_R, KC_T,                 KC_Y, KC_U, KC_I, KC_O, KC_P, KC_BSPC,
        KC_LCTL, KC_A, KC_S, KC_D, KC_F, KC_G,                 KC_H, KC_J, KC_K, KC_L, KC_SCLN, KC_LBRC,
        KC_LSFT, KC_Z, KC_X, KC_C, KC_V, KC_B,                 KC_N, KC_M, KC_COMM, KC_DOT, MAC_MINS, KC_RSFT,
        KC_LGUI, TH_LEFT, KC_SPC, KC_ENT, TH_RIGHT, KC_LALT
    ),
    [1] = LAYOUT(
        KC_ESC, MAC_EXLM, MAC_AT, MAC_HASH, MAC_DLR, MAC_PERC, KC_PGUP, G(KC_LEFT), KC_UP, G(KC_RGHT), KC_DEL, KC_BSPC,
        KC_TRNS, MAC_AMPR, MAC_PIPE, MAC_BSLS, MAC_TILD, MAC_CIRC, KC_PGDN, KC_LEFT, KC_DOWN, KC_RGHT, KC_TRNS, KC_TRNS,
        KC_TRNS, MAC_GRV, MAC_DQUO, MAC_QUOT, MAC_SCLN, MAC_COLN, A(KC_LEFT), A(KC_RGHT), G(KC_UP), G(KC_DOWN), KC_TRNS, KC_TRNS,
        KC_TRNS, TH_LEFT, KC_TRNS, KC_TRNS, TH_RIGHT, KC_TRNS
    ),
    [2] = LAYOUT(
        QK_BOOT, KC_F1, KC_F2, KC_F3, KC_F4, KC_F5, KC_F6, KC_F7, KC_F8, KC_F9, KC_F10, KC_F11,
        SGUI(KC_4), SGUI(KC_3), SGUI(KC_5), C(SGUI(KC_4)), G(KC_SPC), C(G(KC_SPC)), KC_MCTL, KC_LPAD, KC_BRID, KC_BRIU, C(G(KC_Q)), KC_F12,
        G(KC_Z), G(KC_X), G(KC_C), G(KC_V), S(G(KC_Z)), S(A(G(KC_V))), KC_MPRV, KC_MPLY, KC_MNXT, KC_VOLD, KC_VOLU, KC_MUTE,
        KC_TRNS, TH_LEFT, KC_TRNS, KC_TRNS, TH_RIGHT, KC_TRNS
    ),
    [3] = LAYOUT(
        KC_TRNS, MAC_ASTR, KC_7, KC_8, KC_9, MAC_MINS, RM_TOGG, RM_PREV, RM_NEXT, KC_NO, KC_NO, KC_NO,
        KC_TRNS, MAC_SLSH, KC_4, KC_5, KC_6, MAC_PLUS, RM_HUED, RM_HUEU, RM_VALD, RM_VALU, KC_NO, KC_NO,
        KC_TRNS, KC_DOT, KC_1, KC_2, KC_3, MAC_EQL, RM_SATD, RM_SATU, RM_SPDD, RM_SPDU, KC_NO, KC_NO,
        KC_COMM, TH_LEFT, KC_0, KC_TRNS, TH_RIGHT, KC_TRNS
    ),
    [4] = LAYOUT(
        KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, MAC_ASTR, KC_7, KC_8, KC_9, MAC_MINS, KC_TRNS,
        KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, MAC_SLSH, KC_4, KC_5, KC_6, MAC_PLUS, MAC_EQL,
        KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_COMM, KC_1, KC_2, KC_3, KC_DOT, KC_TRNS,
        KC_TRNS, KC_TRNS, KC_TRNS, KC_0, KC_TRNS, KC_TRNS
    ),
    [5] = LAYOUT(
        KC_TRNS, MAC_IEXL, MAC_EXLM, MAC_IQUE, MAC_QUES, MAC_AT, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS,
        KC_TRNS, MAC_LABK, MAC_RABK, MAC_LPRN, MAC_RPRN, MAC_UNDS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS,
        KC_TRNS, MAC_LCBR, MAC_RCBR, MAC_LBRC, MAC_RBRC, MAC_DEG, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS,
        KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS
    )
};

bool get_hold_on_other_key_press(uint16_t keycode, keyrecord_t *record) {
    (void)record;
    return keycode == TH_LEFT || keycode == TH_RIGHT;
}

bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    static uint16_t shift_started;
    static bool shift_alone;
    if (keycode == KC_LSFT) {
        if (record->event.pressed) {
            shift_started = timer_read();
            shift_alone = true;
        } else {
            if (shift_alone && timer_elapsed(shift_started) >= 400) tap_code_delay(KC_CAPS, 100);
            shift_alone = false;
        }
    } else {
        shift_alone = false;
    }
    if ((keycode == TH_LEFT || keycode == TH_RIGHT) && record->tap.count) {
        if (record->event.pressed) {
            uint8_t layer = get_highest_layer(layer_state);
            uint8_t next = 0;
            if (layer == 0) next = keycode == TH_LEFT ? 1 : 2;
            else if (layer == 1 && keycode == TH_RIGHT) next = 3;
            else if (layer == 2 && keycode == TH_LEFT) next = 3;
            layer_clear();
            if (next) layer_on(next);
        }
        return false;
    }
    return true;
}

bool rgb_matrix_indicators_advanced_user(uint8_t led_min, uint8_t led_max) {
    // RGB values match layout.js; scale the requested color by current brightness.
    static const uint8_t PROGMEM colors[5][3] = {
        {0x38, 0xbd, 0xf8}, {0xc0, 0x84, 0xfc}, {0xf5, 0x9e, 0x0b},
        {0x34, 0xd3, 0x99}, {0xfb, 0x71, 0x85}
    };
    uint8_t layer = get_highest_layer(layer_state);
    uint8_t value = rgb_matrix_get_val();
    if (layer >= 1 && layer <= 5) {
        uint8_t r = (uint16_t)pgm_read_byte(&colors[layer - 1][0]) * value / 255;
        uint8_t g = (uint16_t)pgm_read_byte(&colors[layer - 1][1]) * value / 255;
        uint8_t b = (uint16_t)pgm_read_byte(&colors[layer - 1][2]) * value / 255;
        for (uint8_t i = led_min; i < led_max; i++) rgb_matrix_set_color(i, r, g, b);
    }
    uint8_t shift_led = g_led_config.matrix_co[2][0];
    if (host_keyboard_led_state().caps_lock && shift_led >= led_min && shift_led < led_max)
        rgb_matrix_set_color(shift_led, value, value, value);
    return false;
}

oled_rotation_t oled_init_user(oled_rotation_t rotation) {
    (void)rotation;
    return !is_keyboard_left() && FLIP_RIGHT_OLED ? OLED_ROTATION_90 : OLED_ROTATION_270;
}

static void draw_bitmap(const uint8_t *bitmap, uint8_t first, uint8_t height, bool clear) {
    for (uint8_t y = 0; y < height; y++) {
        for (uint8_t byte = 0; byte < 4; byte++) {
            uint8_t bits = pgm_read_byte(bitmap + (uint16_t)y * 4 + byte);
            for (uint8_t bit = 0; bit < 8; bit++) {
                bool on = bits & (0x80 >> bit);
                if (on || clear) oled_write_pixel(byte * 8 + bit, first + y, on);
            }
        }
    }
}

bool oled_task_user(void) {
    static bool redraw = true;
    static uint32_t frame_timer;
    static uint8_t frame;
    if (last_input_activity_elapsed() >= OLED_TIMEOUT) {
        oled_off();
        redraw = true;
        return false;
    }
    if (!is_oled_on()) { oled_on(); redraw = true; }
    if (is_keyboard_master()) {
        static uint8_t previous_layer = 255;
        uint8_t layer = get_highest_layer(layer_state);
        if (redraw || previous_layer != layer) {
            // Stretch the default font vertically, without storing another font.
            uint8_t glyphs[32];
            oled_set_cursor(0, 0);
            switch (layer) {
                case 1: oled_write_P(PSTR("NAV  "), false); break;
                case 2: oled_write_P(PSTR("SIST "), false); break;
                case 3: oled_write_P(PSTR("NUM  "), false); break;
                case 4: oled_write_P(PSTR("NUMS "), false); break;
                case 5: oled_write_P(PSTR("SIMB "), false); break;
                default: oled_write_P(PSTR("BASE "), false); break;
            }
            oled_buffer_reader_t reader = oled_read_raw(0);
            for (uint8_t x = 0; x < 32; x++) glyphs[x] = reader.current_element[x];
            for (uint8_t x = 0; x < 32; x++) {
                for (uint8_t y = 0; y < 8; y++) {
                    bool on = glyphs[x] & (1 << y);
                    oled_write_pixel(x, 2 * y, on);
                    oled_write_pixel(x, 2 * y + 1, on);
                }
            }
            previous_layer = layer;
            redraw = false;
        }
        uint8_t mods = get_mods();
        // Explicit rows avoid advancing twice when a five-character line wraps.
        oled_set_cursor(0, 2); oled_write_P(PSTR("SHIFT"), mods & MOD_MASK_SHIFT);
        oled_set_cursor(0, 3); oled_write_P(PSTR("CTRL "), mods & MOD_MASK_CTRL);
        oled_set_cursor(0, 4); oled_write_P(PSTR("ALT  "), mods & MOD_MASK_ALT);
        oled_set_cursor(0, 5); oled_write_P(PSTR("CMD  "), mods & MOD_MASK_GUI);
        oled_set_cursor(0, 6); oled_write_P(PSTR("MAYUS"), host_keyboard_led_state().caps_lock);
        oled_set_cursor(0, 7); oled_write_P(PSTR("WPM  "), false);
        oled_set_cursor(0, 8); oled_write(get_u8_str(get_current_wpm(), ' '), false);
    } else {
        if (redraw) {
            oled_clear();
            draw_bitmap(velion_static, 0, 128, false);
            draw_bitmap(velion_orb_frames[frame], VELION_ORB_Y, VELION_ORB_H, true);
            frame_timer = timer_read32();
            redraw = false;
        } else if (timer_elapsed32(frame_timer) >= VELION_FRAME_MS) {
            frame_timer = timer_read32();
            frame = (frame + 1) % VELION_ANIM_FRAMES;
            draw_bitmap(velion_orb_frames[frame], VELION_ORB_Y, VELION_ORB_H, true);
        }
    }
    return false;
}
