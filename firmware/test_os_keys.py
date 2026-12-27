"""Host-compiled behavioral checks for the OS-aware key resolver."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Expected host keycodes are independent of the implementation's tables.
SYMBOLS = {
    'EXLM': ('S(KC_1)', 'S(KC_1)'), 'AT': ('A(KC_Q)', 'ALGR(KC_Q)'),
    'HASH': ('S(KC_3)', 'S(KC_3)'), 'DLR': ('S(KC_4)', 'S(KC_4)'),
    'PERC': ('S(KC_5)', 'S(KC_5)'), 'AMPR': ('S(KC_6)', 'S(KC_6)'),
    'PIPE': ('KC_GRV', 'KC_GRV'), 'BSLS': ('A(KC_MINS)', 'ALGR(KC_MINS)'),
    'TILD': ('A(KC_SCLN)', 'ALGR(KC_RBRC)'), 'CIRC': ('S(A(KC_QUOT))', 'ALGR(KC_QUOT)'),
    'GRV': ('S(A(KC_GRV))', 'ALGR(KC_NUHS)'), 'DQUO': ('S(KC_2)', 'S(KC_2)'),
    'QUOT': ('KC_MINS', 'KC_MINS'), 'SCLN': ('S(KC_COMM)', 'S(KC_COMM)'),
    'COLN': ('S(KC_DOT)', 'S(KC_DOT)'), 'ASTR': ('S(KC_RBRC)', 'S(KC_RBRC)'),
    'SLSH': ('S(KC_7)', 'S(KC_7)'), 'PLUS': ('KC_RBRC', 'KC_RBRC'),
    'MINS': ('KC_SLSH', 'KC_SLSH'), 'EQL': ('S(KC_0)', 'S(KC_0)'),
    'IEXL': ('A(KC_1)', 'S(KC_EQL)'), 'IQUE': ('KC_EQL', 'KC_EQL'),
    'QUES': ('S(KC_MINS)', 'S(KC_MINS)'), 'LABK': ('KC_NUBS', 'KC_NUBS'),
    'RABK': ('S(KC_NUBS)', 'S(KC_NUBS)'), 'LPRN': ('S(KC_8)', 'S(KC_8)'),
    'RPRN': ('S(KC_9)', 'S(KC_9)'), 'UNDS': ('S(KC_SLSH)', 'S(KC_SLSH)'),
    'LCBR': ('KC_QUOT', 'KC_QUOT'), 'RCBR': ('KC_NUHS', 'KC_NUHS'),
    'LBRC': ('S(KC_QUOT)', 'S(KC_QUOT)'), 'RBRC': ('S(KC_NUHS)', 'S(KC_NUHS)'),
    'DEG': ('S(KC_GRV)', 'S(KC_GRV)'),
}

SHORTCUTS = {
    'LINE_START': ('G(KC_LEFT)', 'KC_HOME', 'KC_HOME'),
    'LINE_END': ('G(KC_RGHT)', 'KC_END', 'KC_END'),
    'WORD_LEFT': ('A(KC_LEFT)', 'C(KC_LEFT)', 'C(KC_LEFT)'),
    'WORD_RIGHT': ('A(KC_RGHT)', 'C(KC_RGHT)', 'C(KC_RGHT)'),
    'DOC_START': ('G(KC_UP)', 'C(KC_HOME)', 'C(KC_HOME)'),
    'DOC_END': ('G(KC_DOWN)', 'C(KC_END)', 'C(KC_END)'),
    'UNDO': ('G(KC_Z)', 'C(KC_Z)', 'C(KC_Z)'),
    'CUT': ('G(KC_X)', 'C(KC_X)', 'C(KC_X)'),
    'COPY': ('G(KC_C)', 'C(KC_C)', 'C(KC_C)'),
    'PASTE': ('G(KC_V)', 'C(KC_V)', 'C(KC_V)'),
    'REDO': ('S(G(KC_Z))', 'C(KC_Y)', 'C(S(KC_Z))'),
    'PLAIN': ('S(A(G(KC_V)))', 'C(S(KC_V))', 'C(S(KC_V))'),
    'SHOT_AREA': ('S(G(KC_4))', 'S(G(KC_S))', 'S(KC_PSCR)'),
    'SHOT_FULL': ('S(G(KC_3))', 'KC_PSCR', 'KC_PSCR'),
    'SHOT_TOOL': ('S(G(KC_5))', 'S(G(KC_S))', 'KC_PSCR'),
    'SHOT_CLIP': ('C(S(G(KC_4)))', 'S(G(KC_S))', 'S(KC_PSCR)'),
    'SEARCH': ('G(KC_SPC)', 'KC_LGUI', 'KC_LGUI'),
    'EMOJI': ('C(G(KC_SPC))', 'G(KC_DOT)', 'C(KC_DOT)'),
    'LOCK': ('C(G(KC_Q))', 'G(KC_L)', 'G(KC_L)'),
    'MISSION': ('KC_MCTL', 'G(KC_TAB)', 'KC_LGUI'),
    'LAUNCH': ('KC_LPAD', 'KC_LGUI', 'KC_LGUI'),
}


class OSKeyTests(unittest.TestCase):
    def test_layout_positions_and_detection_configuration(self):
        source = (ROOT / 'firmware/velion/keymap.c').read_text()
        rows = re.findall(r'\[(\d)\]\s*=\s*LAYOUT\((.*?)\)\s*[,\n]', source, re.S)
        self.assertEqual(len(rows), 6)
        layouts = {int(n): [key.strip() for key in body.split(',')] for n, body in rows}
        self.assertTrue(all(len(keys) == 42 for keys in layouts.values()))
        for position, key in {7: 'OSK_LINE_START', 9: 'OSK_LINE_END', 30: 'OSK_WORD_LEFT',
                              31: 'OSK_WORD_RIGHT', 32: 'OSK_DOC_START', 33: 'OSK_DOC_END'}.items():
            self.assertEqual(layouts[1][position], key)
        for position, key in enumerate(('OSK_SHOT_AREA', 'OSK_SHOT_FULL', 'OSK_SHOT_TOOL',
                                       'OSK_SHOT_CLIP', 'OSK_SEARCH', 'OSK_EMOJI', 'OSK_MISSION', 'OSK_LAUNCH'), 12):
            self.assertEqual(layouts[2][position], key)
        self.assertEqual(layouts[2][22], 'OSK_LOCK')
        self.assertEqual(layouts[2][24:30], ['OSK_UNDO', 'OSK_CUT', 'OSK_COPY', 'OSK_PASTE', 'OSK_REDO', 'OSK_PLAIN'])
        rules = (ROOT / 'firmware/velion/rules.mk').read_text()
        self.assertRegex(rules, r'(?m)^OS_DETECTION_ENABLE\s*=\s*yes\s*$')
        self.assertRegex(rules, r'(?m)^MAGIC_ENABLE\s*=\s*no\s*$')
        config = (ROOT / 'firmware/velion/config.h').read_text()
        self.assertNotRegex(config, r'(?m)^\s*#\s*define\s+ENABLE_RGB_MATRIX_SOLID_REACTIVE_SIMPLE\b')

    def test_resolver_press_release_and_detection(self):
        # The fake QMK layer captures the full 16-bit argument to the actual resolver.
        expressions = [v for pair in SYMBOLS.values() for v in pair]
        expressions += [v for triple in SHORTCUTS.values() for v in triple]
        kc = sorted(set(re.findall(r'KC_[A-Z0-9_]+', ' '.join(expressions))) | {'KC_LSFT', 'KC_CAPS', 'KC_LCTL', 'KC_LGUI', 'KC_RCTL', 'KC_RGUI'})
        keymap = (ROOT / 'firmware/velion/keymap.c').read_text()
        start = keymap.index('bool wpm_keycode_kb(')
        end = keymap.index('bool rgb_matrix_indicators_advanced_user(', start)
        record_code = keymap[start:end]
        defines = '\n'.join(f'#define {name} {i+1}' for i, name in enumerate(kc))
        cases = []
        for name, (mac, other) in SYMBOLS.items():
            cases.append(f'CHECK(SYM_{name}, {mac}, {other}, {other});')
        for name, (mac, win, linux) in SHORTCUTS.items():
            cases.append(f'CHECK(OSK_{name}, {mac}, {win}, {linux});')
        fallback_enum = ', '.join(['SYM_' + name for name in SYMBOLS] + ['OSK_' + name for name in SHORTCUTS])
        harness = r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#define PROGMEM
#define pgm_read_word(p) (*(const uint16_t *)(p))
#define SAFE_RANGE 0x7e40
#define MATRIX_ROWS 12
#define MATRIX_COLS 6
#define S(k) ((k) | 0x0200)
#define C(k) ((k) | 0x0100)
#define A(k) ((k) | 0x0400)
#define G(k) ((k) | 0x0800)
#define ALGR(k) ((k) | 0x1400)
''' + defines + r'''
typedef enum { OS_UNSURE, OS_LINUX, OS_WINDOWS, OS_MACOS, OS_IOS } os_variant_t;
static struct { bool swap_lctl_lgui, swap_rctl_rgui; } keymap_config;
static uint16_t last_down, last_up;
static unsigned downs, ups;
static void register_code16(uint16_t code) { last_down=code; downs++; }
static void unregister_code16(uint16_t code) { last_up=code; ups++; }
#if __has_include("os_keys.h")
#include "os_keys.h"
#else
/* Before implementation, expose an inert resolver so RED is behavioral. */
enum { ''' + fallback_enum + r''' };
static bool process_detected_host_os_user(os_variant_t os) { (void)os; return true; }
static bool process_os_key(uint16_t code, bool pressed, uint8_t row, uint8_t col) {
    (void)code; (void)pressed; (void)row; (void)col;
    if (false) { register_code16(0); unregister_code16(0); }
    return true;
}
#endif
#define TH_LEFT 0x4001
#define TH_RIGHT 0x4002
typedef struct { struct { bool pressed; struct { uint8_t row,col; } key; } event; struct { uint8_t count; } tap; } keyrecord_t;
static uint16_t now, tapped, wpm_code;
static uint8_t layer_state;
static uint16_t timer_read(void) { return now; }
static uint16_t timer_elapsed(uint16_t start) { return now-start; }
static void tap_code_delay(uint16_t code, unsigned delay) { (void)delay; tapped=code; }
static uint8_t get_highest_layer(uint8_t state) { return state; }
static void layer_clear(void) { layer_state=0; }
static void layer_on(uint8_t layer) { layer_state=layer; }
static bool wpm_keycode_user(uint16_t code) { wpm_code=code; return true; }
''' + record_code + r'''
static bool dispatch(uint16_t code, bool pressed, uint8_t row, uint8_t col) {
    keyrecord_t r = { .event = { .pressed=pressed, .key={row,col} } };
    return process_record_user(code,&r);
}
#define CHECK(k, mac, win, linux) do { \
  const uint16_t expected[] = {mac, win, linux}; \
  const os_variant_t oses[] = {OS_MACOS, OS_WINDOWS, OS_LINUX}; \
  for (int i=0;i<3;i++) { \
    process_detected_host_os_user(oses[i]); \
    unsigned d=downs, u=ups; \
    if (dispatch(k, true, 0, 0) || downs!=d+1 || last_down!=expected[i]) { fprintf(stderr,"press %s os %d got %x expected %x\n", #k,i,last_down,expected[i]); return 1; } \
    if (dispatch(k, false, 0, 0) || ups!=u+1 || last_up!=expected[i]) { fprintf(stderr,"release %s os %d got %x expected %x\n",#k,i,last_up,expected[i]); return 1; } \
  } \
} while (0)
#define CHECK_MOD(os, key, expected) do { \
    process_detected_host_os_user(os); unsigned d=downs,u=ups; \
    if (dispatch(key,true,2,1) || downs!=d+1 || last_down!=(expected)) { fprintf(stderr,"modifier press %s os %d\n",#key,os); return 20; } \
    if (dispatch(key,false,2,1) || ups!=u+1 || last_up!=(expected)) { fprintf(stderr,"modifier release %s os %d\n",#key,os); return 21; } \
} while (0)
int main(void) {
    CHECK_MOD(OS_UNSURE, KC_LGUI, KC_LGUI);
    CHECK_MOD(OS_MACOS, KC_LCTL, KC_LCTL);
    CHECK_MOD(OS_WINDOWS, KC_LGUI, KC_LCTL);
    CHECK_MOD(OS_WINDOWS, KC_LCTL, KC_LGUI);
    CHECK_MOD(OS_LINUX, KC_RGUI, KC_RCTL);
    CHECK_MOD(OS_LINUX, KC_RCTL, KC_RGUI);
    process_detected_host_os_user(OS_MACOS);
    if (dispatch(KC_LGUI,true,2,1)) return 22;
    process_detected_host_os_user(OS_WINDOWS);
    if (dispatch(KC_LGUI,false,2,1) || last_up!=KC_LGUI) return 23;
    if (dispatch(KC_LCTL,true,2,1) || last_down!=KC_LGUI) return 24;
    process_detected_host_os_user(OS_MACOS);
    if (dispatch(KC_LCTL,false,2,1) || last_up!=KC_LGUI) return 25;
''' + '\n'.join(cases) + r'''
    process_detected_host_os_user(OS_UNSURE);
    if (keymap_config.swap_lctl_lgui || keymap_config.swap_rctl_rgui) return 2;
    dispatch(SYM_AT, true, 1, 1);
    if (last_down != A(KC_Q)) return 3;
    process_detected_host_os_user(OS_WINDOWS);
    if (!keymap_config.swap_lctl_lgui || !keymap_config.swap_rctl_rgui) return 4;
    dispatch(SYM_AT, false, 1, 1);
    if (last_up != A(KC_Q)) return 5;
    process_detected_host_os_user(OS_LINUX);
    if (!keymap_config.swap_lctl_lgui || !keymap_config.swap_rctl_rgui) return 6;
    process_detected_host_os_user(OS_MACOS);
    if (keymap_config.swap_lctl_lgui || keymap_config.swap_rctl_rgui) return 7;
    if (!dispatch(0, true, 0, 0)) return 8;
    if (!wpm_keycode_kb(SYM_AT) || wpm_code != A(KC_Q)) return 9;
    if (!wpm_keycode_kb(KC_Q) || wpm_code != KC_Q) return 10;
    now=0; dispatch(KC_LSFT,true,0,0); now=400; dispatch(KC_LSFT,false,0,0);
    if (tapped!=KC_CAPS) return 11;
    tapped=0; now=0; dispatch(KC_LSFT,true,0,0); dispatch(KC_Q,true,0,1); now=500; dispatch(KC_LSFT,false,0,0);
    if (tapped) return 12;
    keyrecord_t r = { .event = { .pressed=true }, .tap = { .count=1 } };
    if (!get_hold_on_other_key_press(TH_LEFT,&r) || process_record_user(TH_LEFT,&r) || layer_state!=1) return 13;
    if (process_record_user(TH_RIGHT,&r) || layer_state!=3) return 14;
    if (process_record_user(TH_RIGHT,&r) || layer_state!=0) return 15;
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            src, exe = path / 'test.c', path / 'test'
            src.write_text(harness)
            build = subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                                    '-I', str(ROOT / 'firmware/velion'), str(src), '-o', str(exe)],
                                   text=True, capture_output=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(exe)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)


class HostFreshnessTests(unittest.TestCase):
    def test_oled_group_visibility_and_incremental_redraw(self):
        ui = (ROOT / 'firmware/velion/left_ui.h').read_text()
        fallback = '' if 'left_ui_render_fresh(' in ui else '''
#define left_ui_render_fresh(c,l,m,cap,w,f,t,cpu,media,track,force) \\
    left_ui_render(c,l,m,cap,w,(f)!=0,t,cpu,media,track,force)
'''
        harness = r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#define PROGMEM
#define pgm_read_byte(p) (*(const uint8_t *)(p))
static uint8_t screen[128][32];
static unsigned writes;
static void oled_write_pixel(uint8_t x,uint8_t y,bool v) { screen[y][x]=v; writes++; }
static void oled_clear(void) { memset(screen,0,sizeof(screen)); writes++; }
#include "left_ui.h"
''' + fallback + r'''
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"line %d: %s\n",__LINE__,#x); return 1; } } while (0)
static int ink(int a,int b) { int n=0; for(int y=a;y<=b;y++) for(int x=0;x<32;x++) n+=screen[y][x]; return n; }
int main(void) {
    left_ui_cache_t cache={0}, fresh={0}; uint8_t saved[128][32];
    left_ui_render_fresh(&cache,0,0,0,0,1,735,32,1,"MUSIC",true);
    CHECK(ink(63,70)>0 && ink(73,83)==0 && ink(87,106)==0);
    for (int flags=1;flags<8;flags++) {
        left_ui_render_fresh(&cache,0,0,0,0,flags,735,32,1,"MUSIC",false);
        CHECK((ink(63,70)>0)==!!(flags&1));
        CHECK((ink(73,83)>0)==!!(flags&2));
        CHECK((ink(87,106)>0)==!!(flags&4));
        memcpy(saved,screen,sizeof screen); writes=0;
        left_ui_render_fresh(&cache,0,0,0,0,flags,735,32,1,"MUSIC",false);
        CHECK(writes==0);
        left_ui_render_fresh(&fresh,0,0,0,0,flags,735,32,1,"MUSIC",true);
        CHECK(!memcmp(saved,screen,sizeof screen));
    }
    left_ui_render_fresh(&cache,0,0,0,0,0,735,32,1,"MUSIC",false);
    memcpy(saved,screen,sizeof screen);
    left_ui_render_fresh(&fresh,0,0,0,0,0,735,32,1,"MUSIC",true);
    CHECK(!memcmp(saved,screen,sizeof screen)); CHECK(ink(70,101)>0);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / 'progmem.h').write_text('#pragma once\n')
            src, exe = path / 'test.c', path / 'test'
            src.write_text(harness)
            build = subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Wno-unused-function',
                                    '-I', str(path), '-I', str(ROOT / 'firmware/velion'), '-I', str(ROOT / 'oled'),
                                    str(src), '-o', str(exe)], text=True, capture_output=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(exe)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)

    def test_independent_groups_and_expiry(self):
        source = (ROOT / 'firmware/velion/keymap.c').read_text()
        code = re.search(r'// HOST_STATUS_BEGIN\n(.*?)// HOST_STATUS_END', source, re.S).group(1)
        # The old firmware has one global timestamp; expose that behavior for RED.
        if 'host_time_fresh(' not in code:
            code += '''
static bool host_time_fresh(void) { return host_present(); }
static bool host_metrics_fresh(void) { return host_present(); }
static bool host_media_fresh(void) { return host_present() && host_status.media; }
'''
        harness = r'''
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdio.h>
enum { id_custom_set_value=7, id_custom_channel=0, id_unhandled=255 };
static uint32_t now;
static uint32_t timer_read32(void) { return now; }
static uint32_t timer_elapsed32(uint32_t then) { return now - then; }
static uint16_t timer_read(void) { return now; }
static uint16_t timer_elapsed(uint16_t then) { return (uint16_t)(now - then); }
''' + code + r'''
static int send(uint8_t id, uint8_t a, uint8_t b, uint8_t c) {
    uint8_t p[32]={7,0,id,a,b,c};
    via_custom_value_command_kb(p,32);
    return p[0];
}
#define EXPECT(x) do { if (!(x)) { fprintf(stderr, "line %d: %s\n", __LINE__, #x); return 1; } } while (0)
int main(void) {
    EXPECT(!host_time_fresh() && !host_metrics_fresh() && !host_media_fresh() && !host_present());
    EXPECT(send(1,12,34,0)==7);
    EXPECT(host_time_fresh() && !host_metrics_fresh() && !host_media_fresh() && host_present());
    now=5000; EXPECT(send(2,45,0,0)==7); EXPECT(send(4,1,0,0)==7);
    EXPECT(host_time_fresh() && host_metrics_fresh() && host_media_fresh());
    now=10000; EXPECT(!host_time_fresh() && host_metrics_fresh() && host_media_fresh());
    EXPECT(send(1,12,34,10)==7);
    now=14999; EXPECT(host_time_fresh() && host_metrics_fresh() && host_media_fresh());
    EXPECT(send(2,101,0,0)==255); EXPECT(send(4,3,0,0)==255);
    now=15000; EXPECT(host_time_fresh() && !host_metrics_fresh() && !host_media_fresh());
    EXPECT(send(4,2,0,0)==7); EXPECT(host_media_fresh());
    EXPECT(send(4,0,0,0)==7); EXPECT(!host_media_fresh());
    now=20000; EXPECT(!host_present());
    now=65530; EXPECT(send(3,80,0,0)==7); EXPECT(send(4,1,0,0)==7);
    now=75529; EXPECT(host_metrics_fresh() && host_media_fresh());
    now=75530; EXPECT(!host_metrics_fresh() && !host_media_fresh());
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            src, exe = path / 'test.c', path / 'test'
            src.write_text(harness)
            build = subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Wno-unused-function',
                                    str(src), '-o', str(exe)], text=True, capture_output=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(exe)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)


if __name__ == '__main__':
    unittest.main()
