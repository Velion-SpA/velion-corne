// Portrait OLED renderer. The host preview compiles this same code.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "velion_font.h"
#include "velion_anim.h"

typedef struct {
    uint8_t layer, mods, wpm, cpu, media, host_flags;
    uint16_t minutes;
    bool caps, initialized;
    char marquee[5];
} left_ui_cache_t;

static void left_char(uint8_t x, uint8_t y, uint8_t ch, uint8_t sy, bool inverse) {
    if (ch < 32 || ch > 95) ch = '?';
    for (uint8_t col = 0; col < 6; col++) {
        uint8_t bits = pgm_read_byte(&font[(uint16_t)(ch - 32) * 6 + col]);
        for (uint8_t row = 0; row < 8; row++) {
            bool on = ((bits >> row) & 1) != 0;
            for (uint8_t n = 0; n < sy; n++) oled_write_pixel(x + col, y + row * sy + n, on != inverse);
        }
    }
}

static void left_text(uint8_t x, uint8_t y, const char *text, uint8_t count, uint8_t sy, bool inverse) {
    for (uint8_t i = 0; i < count; i++) left_char(x + i * 6, y, text[i], sy, inverse);
}

static void left_bar(uint8_t y, uint8_t value, uint8_t max) {
    uint8_t fill = (uint16_t)(value > max ? max : value) * 24 / max;
    for (uint8_t x = 0; x < 26; x++) {
        oled_write_pixel(x + 3, y, x == 0 || x == 25 || x <= fill);
        oled_write_pixel(x + 3, y + 1, x == 0 || x == 25 || x <= fill);
    }
}

static void left_layer(uint8_t layer) {
    char name[4] = {'B','A','S','E'};
    char mode[4] = {'H','O','M','E'};
    switch (layer) {
        case 1: name[0]='N'; name[1]='A'; name[2]='V'; name[3]=' '; break;
        case 2: name[0]='S'; name[1]='I'; name[2]='S'; name[3]='T'; break;
        case 3: case 4: name[0]='N'; name[1]='U'; name[2]='M'; name[3]=' '; break;
        case 5: name[0]='S'; name[1]='I'; name[2]='M'; name[3]='B'; break;
    }
    if (layer >= 1 && layer <= 3) { mode[0]='F'; mode[1]='I'; mode[2]='J'; mode[3]='O'; }
    if (layer >= 4) { mode[0]='H'; mode[1]='O'; mode[2]='L'; mode[3]='D'; }
    left_text(4, 1, name, 4, 2, false);
    left_text(4, 19, mode, 4, 1, false);
}

static void left_modifiers(uint8_t mods) {
    for (uint8_t i = 0; i < 3; i++) left_char(1 + i * 8, 29, 91 + i, 1, (mods & (1 << i)) != 0);
    // A 7x7 command glyph keeps all four loops legible; its eighth column is padding.
    static const uint8_t PROGMEM command_icon[7] = {VELION_COMMAND_ICON_BYTES};
    for (uint8_t x = 0; x < 8; x++) {
        uint8_t bits = x < 7 ? pgm_read_byte(&command_icon[x]) : 0;
        for (uint8_t y = 0; y < 8; y++)
            oled_write_pixel(24 + x, 29 + y, (((bits >> y) & 1) != 0) != ((mods & 8) != 0));
    }
}

static void left_caps(bool caps) { left_text(4, 40, "CAPS", 4, 1, caps); }

static void left_wpm(uint8_t wpm) {
    // A tiny WPM legend leaves room for three full-size digits.
    static const uint8_t PROGMEM legend[3][5] = {{5,5,7,7,5}, {6,5,6,4,4}, {5,7,7,5,5}};
    for (uint8_t letter=0; letter<3; letter++) for (uint8_t y=0; y<5; y++) {
        uint8_t bits=pgm_read_byte(&legend[letter][y]);
        for (uint8_t x=0; x<3; x++) oled_write_pixel(1 + letter*4 + x, 50 + y, (bits & (4 >> x)) != 0);
    }
    char s[3] = {(char)('0' + wpm / 100), (char)('0' + (wpm / 10) % 10), (char)('0' + wpm % 10)};
    if (wpm < 100) s[0] = ' ';
    if (wpm < 10) s[1] = ' ';
    left_text(13, 49, s, 3, 1, false);
    left_bar(58, wpm, 120);
}

static void left_host(uint8_t flags, uint16_t minutes, uint8_t cpu, uint8_t media, const char *marquee, uint8_t changed) {
    char clock[5] = {' ',' ',' ',' ',' '};
    char usage[5] = {' ',' ',' ',' ',' '};
    char label[4] = {' ',' ',' ',' '};
    char track[5] = {' ',' ',' ',' ',' '};
    if (flags & 1) {
        if (minutes < 1440) {
            uint8_t hour = minutes / 60, min = minutes % 60;
            clock[0]='0'+hour/10; clock[1]='0'+hour%10; clock[2]=':'; clock[3]='0'+min/10; clock[4]='0'+min%10;
        } else { clock[0]='-'; clock[1]='-'; clock[2]=':'; clock[3]='-'; clock[4]='-'; }
    }
    if (flags & 2) {
        usage[0]='C'; usage[1]=cpu == 100 ? '1' : ' '; usage[2]=cpu >= 10 ? '0'+(cpu/10)%10 : ' '; usage[3]='0'+cpu%10; usage[4]='%';
    }
    if (flags & 4) {
        if (media == 1) { label[0]='P'; label[1]='L'; label[2]='A'; label[3]='Y'; }
        if (media == 2) { label[0]='P'; label[1]='A'; label[2]='U'; label[3]='S'; }
        if (media) for (uint8_t i = 0; i < 5; i++) track[i]=marquee[i];
    }
    if (changed & 1) left_text(1, 63, clock, 5, 1, false);
    if (changed & 2) {
        left_text(1, 73, usage, 5, 1, false);
        if (flags & 2) left_bar(82, cpu, 100);
        else for (uint8_t x=3; x<29; x++) for (uint8_t y=82; y<84; y++) oled_write_pixel(x, y, false);
    }
    if (changed & 4) {
        // Tiny play triangle or pause bars, plus a textual state label.
        for (uint8_t y=0; y<7; y++) for (uint8_t x=0; x<5; x++) {
            bool on = (flags & 4) && ((media == 1 && x <= 2 && y >= x && y <= 6 - x) || (media == 2 && (x == 0 || x == 3) && y > 0 && y < 6));
            oled_write_pixel(1 + x, 87 + y, on);
        }
        left_text(7, 87, label, 4, 1, false);
    }
    if (changed & 8) left_text(1, 99, track, 5, 1, false);
}

// Reuse the right display's fixed orb without allocating another bitmap.
static void left_orb(bool on) {
    for (uint8_t y = 0; y < VELION_ORB_H; y++) {
        for (uint8_t byte = 0; byte < 4; byte++) {
            uint8_t bits = pgm_read_byte(&velion_static[(uint16_t)(VELION_ORB_Y + y) * 4 + byte]);
            for (uint8_t bit = 0; bit < 8; bit++)
                if (bits & (0x80 >> bit)) oled_write_pixel(byte * 8 + bit, 70 + y, on);
        }
    }
}

// flags: bit 0 clock, bit 1 CPU/RAM, bit 2 media. No flags draws the orb.
static void left_ui_render_fresh(left_ui_cache_t *cache, uint8_t layer, uint8_t mods, bool caps, uint8_t wpm, uint8_t flags, uint16_t minutes, uint8_t cpu, uint8_t media, const char *marquee, bool force) {
    bool fresh = force || !cache->initialized;
    if (fresh) { oled_clear(); left_text(13, 116, "V", 1, 1, false); }
    if (fresh || cache->layer != layer) left_layer(layer);
    if (fresh || cache->mods != mods) left_modifiers(mods);
    if (fresh || cache->caps != caps) left_caps(caps);
    if (fresh || cache->wpm != wpm) left_wpm(wpm);
    uint8_t changed = fresh ? 15 : 0;
    uint8_t toggled = cache->host_flags ^ flags;
    if ((toggled & 1) || cache->minutes != minutes) changed |= 1;
    if ((toggled & 2) || cache->cpu != cpu) changed |= 2;
    if ((toggled & 4) || cache->media != media) changed |= 12;
    for (uint8_t i=0; i<5; i++) if (cache->marquee[i] != marquee[i]) changed |= 8;
    if (fresh || (!cache->host_flags != !flags)) {
        if (!fresh && !cache->host_flags) left_orb(false);
        left_host(flags, minutes, cpu, media, marquee, 15);
        if (!flags) left_orb(true);
    } else if (flags && changed) {
        left_host(flags, minutes, cpu, media, marquee, changed);
    }
    cache->layer=layer; cache->mods=mods; cache->caps=caps; cache->wpm=wpm;
    cache->host_flags=flags; cache->minutes=minutes; cache->cpu=cpu; cache->media=media;
    for (uint8_t i=0; i<5; i++) cache->marquee[i]=marquee[i];
    cache->initialized=true;
}

// Keep the host preview's original all-or-nothing interface.
static void __attribute__((unused)) left_ui_render(left_ui_cache_t *cache, uint8_t layer, uint8_t mods, bool caps, uint8_t wpm, bool present, uint16_t minutes, uint8_t cpu, uint8_t media, const char *marquee, bool force) {
    left_ui_render_fresh(cache, layer, mods, caps, wpm, present ? 7 : 0, minutes, cpu, media, marquee, force);
}
