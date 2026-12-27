#include QMK_KEYBOARD_H
#include "velion_anim.h"
#include "via.h"
#include "left_ui.h"
#include "os_keys.h"
#include <string.h>

// HOST_STATUS_BEGIN
typedef struct {
    uint8_t hour, minute, second, cpu, ram, media, length, seen;
    char text[48];
    uint32_t time_at, metrics_at, media_at;
} host_status_t;
static host_status_t host_status;
static uint8_t host_scroll;

void via_custom_value_command_kb(uint8_t *data, uint8_t length) {
    if (!length) return;
    if (length < 3 || data[0] != id_custom_set_value || data[1] != id_custom_channel) goto unhandled;
    switch (data[2]) {
        case 1:
            if (length < 6 || data[3] > 23 || data[4] > 59 || data[5] > 59) goto unhandled;
            host_status.hour = data[3]; host_status.minute = data[4]; host_status.second = data[5];
            host_status.time_at = timer_read32();
            host_status.seen |= 2;
            break;
        case 2: case 3:
            if (length < 4 || data[3] > 100) goto unhandled;
            if (data[2] == 2) host_status.cpu = data[3]; else host_status.ram = data[3];
            break;
        case 4:
            if (length < 4 || data[3] > 2) goto unhandled;
            host_status.media = data[3];
            break;
        case 5: {
            if (length < 5 || data[4] > 26 || data[3] > 48 || data[4] > 48 - data[3] || length - 5 < data[4]) goto unhandled;
            for (uint8_t i = 0; i < data[4]; i++) if (data[5 + i] < 32 || data[5 + i] > 126) goto unhandled;
            memcpy(host_status.text + data[3], data + 5, data[4]);
            break;
        }
        case 6:
            if (length < 4 || data[3] > 48) goto unhandled;
            host_status.length = data[3];
            host_scroll = 0;
            break;
        default: goto unhandled;
    }
    if (data[2] == 2 || data[2] == 3) {
        host_status.seen |= 4;
        host_status.metrics_at = timer_read32();
    } else if (data[2] >= 4 && data[2] <= 6) {
        host_status.seen |= 8;
        host_status.media_at = timer_read32();
    }
    return;
unhandled:
    data[0] = id_unhandled;
}

static bool host_time_fresh(void) {
    return (host_status.seen & 2) && timer_elapsed32(host_status.time_at) < 10000;
}
static bool host_metrics_fresh(void) {
    return (host_status.seen & 4) && timer_elapsed32(host_status.metrics_at) < 10000;
}
static bool host_media_fresh(void) {
    return (host_status.seen & 8) && host_status.media && timer_elapsed32(host_status.media_at) < 10000;
}
static bool host_present(void) {
    return host_time_fresh() || host_metrics_fresh() || host_media_fresh();
}

static uint16_t host_minutes(void) {
    uint32_t seconds = (uint32_t)host_status.hour * 3600 + (uint16_t)host_status.minute * 60 + host_status.second;
    seconds += timer_elapsed32(host_status.time_at) / 1000;
    return (seconds / 60) % 1440;
}
// HOST_STATUS_END

#define TH_LEFT LT(4, KC_F13)
#define TH_RIGHT LT(5, KC_F14)

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [0] = LAYOUT(
        KC_TAB,  KC_Q, KC_W, KC_E, KC_R, KC_T,                 KC_Y, KC_U, KC_I, KC_O, KC_P, KC_BSPC,
        KC_LCTL, KC_A, KC_S, KC_D, KC_F, KC_G,                 KC_H, KC_J, KC_K, KC_L, KC_SCLN, KC_LBRC,
        KC_LSFT, KC_Z, KC_X, KC_C, KC_V, KC_B,                 KC_N, KC_M, KC_COMM, KC_DOT, SYM_MINS, KC_RSFT,
        KC_LGUI, TH_LEFT, KC_SPC, KC_ENT, TH_RIGHT, KC_LALT
    ),
    [1] = LAYOUT(
        KC_ESC, SYM_EXLM, SYM_AT, SYM_HASH, SYM_DLR, SYM_PERC, KC_PGUP, OSK_LINE_START, KC_UP, OSK_LINE_END, KC_DEL, KC_BSPC,
        KC_TRNS, SYM_AMPR, SYM_PIPE, SYM_BSLS, SYM_TILD, SYM_CIRC, KC_PGDN, KC_LEFT, KC_DOWN, KC_RGHT, KC_TRNS, KC_TRNS,
        KC_TRNS, SYM_GRV, SYM_DQUO, SYM_QUOT, SYM_SCLN, SYM_COLN, OSK_WORD_LEFT, OSK_WORD_RIGHT, OSK_DOC_START, OSK_DOC_END, KC_TRNS, KC_TRNS,
        KC_TRNS, TH_LEFT, KC_TRNS, KC_TRNS, TH_RIGHT, KC_TRNS
    ),
    [2] = LAYOUT(
        QK_BOOT, KC_F1, KC_F2, KC_F3, KC_F4, KC_F5, KC_F6, KC_F7, KC_F8, KC_F9, KC_F10, KC_F11,
        OSK_SHOT_AREA, OSK_SHOT_FULL, OSK_SHOT_TOOL, OSK_SHOT_CLIP, OSK_SEARCH, OSK_EMOJI, OSK_MISSION, OSK_LAUNCH, KC_BRID, KC_BRIU, OSK_LOCK, KC_F12,
        OSK_UNDO, OSK_CUT, OSK_COPY, OSK_PASTE, OSK_REDO, OSK_PLAIN, KC_MPRV, KC_MPLY, KC_MNXT, KC_VOLD, KC_VOLU, KC_MUTE,
        KC_TRNS, TH_LEFT, KC_TRNS, KC_TRNS, TH_RIGHT, KC_TRNS
    ),
    [3] = LAYOUT(
        KC_TRNS, SYM_ASTR, KC_7, KC_8, KC_9, SYM_MINS, RM_TOGG, RM_PREV, RM_NEXT, KC_NO, KC_NO, KC_NO,
        KC_TRNS, SYM_SLSH, KC_4, KC_5, KC_6, SYM_PLUS, RM_HUED, RM_HUEU, RM_VALD, RM_VALU, KC_NO, KC_NO,
        KC_TRNS, KC_DOT, KC_1, KC_2, KC_3, SYM_EQL, RM_SATD, RM_SATU, RM_SPDD, RM_SPDU, KC_NO, KC_NO,
        KC_COMM, TH_LEFT, KC_0, KC_TRNS, TH_RIGHT, KC_TRNS
    ),
    [4] = LAYOUT(
        KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, SYM_ASTR, KC_7, KC_8, KC_9, SYM_MINS, KC_TRNS,
        KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, SYM_SLSH, KC_4, KC_5, KC_6, SYM_PLUS, SYM_EQL,
        KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_COMM, KC_1, KC_2, KC_3, KC_DOT, KC_TRNS,
        KC_TRNS, KC_TRNS, KC_TRNS, KC_0, KC_TRNS, KC_TRNS
    ),
    [5] = LAYOUT(
        KC_TRNS, SYM_IEXL, SYM_EXLM, SYM_IQUE, SYM_QUES, SYM_AT, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS,
        KC_TRNS, SYM_LABK, SYM_RABK, SYM_LPRN, SYM_RPRN, SYM_UNDS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS,
        KC_TRNS, SYM_LCBR, SYM_RCBR, SYM_LBRC, SYM_RBRC, SYM_DEG, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS,
        KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS, KC_TRNS
    )
};


// Ignore any saved swap until OS detection has resolved.
void keyboard_post_init_user(void) {
    process_detected_host_os_user(OS_UNSURE);
}

// Preserve QMK's normal WPM filtering for the original Mac keycode.
bool wpm_keycode_kb(uint16_t keycode) {
    if (keycode >= SYM_EXLM && keycode <= SYM_DEG)
        keycode = pgm_read_word(&os_keymap[keycode - SYM_EXLM][0]);
    return wpm_keycode_user(keycode);
}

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
    if (!process_os_key(keycode, record->event.pressed, record->event.key.row, record->event.key.col)) return false;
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

// Restore the fixed background under old satellites, then paint the new ones.
static void draw_satellites(uint8_t frame, bool restore) {
    for (uint8_t i = 0; i < 3; i++) {
        uint8_t x = pgm_read_byte(&velion_satellites[frame][i][0]);
        uint8_t y = pgm_read_byte(&velion_satellites[frame][i][1]);
        for (int8_t dy = -1; dy <= 1; dy++) {
            for (int8_t dx = -1; dx <= 1; dx++) {
                uint8_t px = x + dx, py = y + dy;
                uint8_t bits = pgm_read_byte(&velion_static[(uint16_t)py * 4 + px / 8]);
                oled_write_pixel(px, py, !restore || (bits & (0x80 >> (px % 8))));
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
        static left_ui_cache_t cache;
        static uint8_t shown_os = 255;
        static uint16_t scroll_timer;
        uint8_t mods = get_mods();
        uint8_t icons = ((mods & MOD_MASK_SHIFT) ? 1 : 0) | ((mods & MOD_MASK_CTRL) ? 2 : 0) |
                        ((mods & MOD_MASK_ALT) ? 4 : 0) | ((mods & MOD_MASK_GUI) ? 8 : 0);
        bool present = host_present();
        uint8_t host_flags = (host_time_fresh() ? 1 : 0) | (host_metrics_fresh() ? 2 : 0) | (host_media_fresh() ? 4 : 0);
        if (timer_elapsed(scroll_timer) >= 800) {
            scroll_timer = timer_read();
            if (host_status.length > 5 && ++host_scroll >= host_status.length + 3) host_scroll = 0;
        }
        char marquee[5] = {' ', ' ', ' ', ' ', ' '};
        if ((host_flags & 4) && host_status.length) {
            for (uint8_t i = 0; i < 5; i++) {
                uint8_t pos = (host_scroll + i) % (host_status.length + 3);
                if (pos < host_status.length) {
                    uint8_t ch = host_status.text[pos];
                    if (ch >= 'a' && ch <= 'z') ch -= 'a' - 'A';
                    marquee[i] = ((ch >= 32 && ch <= 90) || ch == '_') ? ch : '?';
                }
            }
        }
        uint16_t minutes = (host_flags & 1) ? host_minutes() : 65535;
        left_ui_render_fresh(&cache, get_highest_layer(layer_state), icons, host_keyboard_led_state().caps_lock,
                             get_current_wpm(), present ? host_flags : 0, minutes, (host_flags & 2) ? host_status.cpu : 0,
                             (host_flags & 4) ? host_status.media : 0, marquee, redraw);
        if (redraw || shown_os != os_key_host) {
            char label[3] = {os_key_host == 1 ? 'W' : os_key_host == 2 ? 'L' : 'M',
                             os_key_host == 1 ? 'I' : os_key_host == 2 ? 'N' : 'A',
                             os_key_host == 1 ? 'N' : os_key_host == 2 ? 'X' : 'C'};
            left_text(7, 116, label, 3, 1, false);
            shown_os = os_key_host;
        }
        redraw = false;
    } else {
        if (redraw) {
            oled_clear();
            draw_bitmap(velion_static, 0, 128, false);
            draw_satellites(frame, false);
            frame_timer = timer_read32();
            redraw = false;
        } else if (timer_elapsed32(frame_timer) >= VELION_FRAME_MS) {
            frame_timer = timer_read32();
            draw_satellites(frame, true);
            frame = (frame + 1) % VELION_ANIM_FRAMES;
            draw_satellites(frame, false);
        }
    }
    return false;
}
