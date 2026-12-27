#pragma once

#define MASTER_LEFT
#define DYNAMIC_KEYMAP_LAYER_COUNT 6
#define TAPPING_TERM 200
#define HOLD_ON_OTHER_KEY_PRESS_PER_KEY
#define SPLIT_LAYER_STATE_ENABLE
#define SPLIT_LED_STATE_ENABLE
#define SPLIT_MODS_ENABLE
#define SPLIT_ACTIVITY_ENABLE
#define OLED_TIMEOUT 60000
// Change to 1 if the right display is physically mounted the other way around.
#define FLIP_RIGHT_OLED 0
#define OLED_FONT_H "drivers/oled/glcdfont.c"
// Base layer: solid Velion cyan-turquoise (accent #00E5FF, nudged a little toward green
// because WS2812 LEDs render cyan bluish). Change it live with Capa 3 → Color ← / →.
#define RGB_MATRIX_DEFAULT_MODE RGB_MATRIX_SOLID_COLOR
#define RGB_MATRIX_DEFAULT_HUE 125
#define RGB_MATRIX_DEFAULT_SAT 255
#define RGB_MATRIX_DEFAULT_VAL 100
#define RGB_MATRIX_MAXIMUM_BRIGHTNESS 120
#define ENABLE_RGB_MATRIX_BREATHING
#define ENABLE_RGB_MATRIX_CYCLE_ALL
#define ENABLE_RGB_MATRIX_SOLID_REACTIVE_SIMPLE

// Flash savings for the ATmega32U4 (28,672 bytes).
#define LAYER_STATE_8BIT
#define NO_ACTION_ONESHOT
#define NO_MUSIC_MODE
#undef LOCKING_SUPPORT_ENABLE
#undef LOCKING_RESYNC_ENABLE
