#!/usr/bin/env python3
"""Generate the compact font and render the firmware's actual left OLED code."""
import subprocess
import tempfile
from pathlib import Path
from velion_logo import write_preview

ROOT = Path(__file__).resolve().parents[1]
FONT = {
 ' ':('00000',)*7,
 '?':('01110','10001','00001','00010','00100','00000','00100'),
 '!':('00100','00100','00100','00100','00100','00000','00100'),
 '"':('01010','01010','01010','00000','00000','00000','00000'),
 '#':('01010','11111','01010','01010','11111','01010','00000'),
 '$':('00100','01111','10100','01110','00101','11110','00100'),
 '&':('01100','10010','10100','01000','10101','10010','01101'),
 "'":('00100','00100','01000','00000','00000','00000','00000'),
 '(':('00010','00100','01000','01000','01000','00100','00010'),
 ')':('01000','00100','00010','00010','00010','00100','01000'),
 '*':('00000','10101','01110','11111','01110','10101','00000'),
 '+':('00000','00100','00100','11111','00100','00100','00000'),
 ',':('00000','00000','00000','00000','00110','00100','01000'),
 ';':('00000','00110','00110','00000','00110','00100','01000'),
 '<':('00010','00100','01000','10000','01000','00100','00010'),
 '=':('00000','00000','11111','00000','11111','00000','00000'),
 '>':('01000','00100','00010','00001','00010','00100','01000'),
 '@':('01110','10001','10111','10101','10111','10000','01111'),
 '_':('00000','00000','00000','00000','00000','00000','11111'),
 '%':('11001','11010','00100','01000','10110','00110','00000'),
 '-':('00000','00000','00000','11111','00000','00000','00000'),
 '.':('00000','00000','00000','00000','00000','00110','00110'),
 ':':('00000','00110','00110','00000','00110','00110','00000'),
 '/':('00001','00010','00010','00100','01000','01000','10000'),
 '0':('01110','10001','10011','10101','11001','10001','01110'),
 '1':('00100','01100','00100','00100','00100','00100','01110'),
 '2':('01110','10001','00001','00010','00100','01000','11111'),
 '3':('11110','00001','00001','01110','00001','00001','11110'),
 '4':('00010','00110','01010','10010','11111','00010','00010'),
 '5':('11111','10000','10000','11110','00001','00001','11110'),
 '6':('01110','10000','10000','11110','10001','10001','01110'),
 '7':('11111','00001','00010','00100','01000','01000','01000'),
 '8':('01110','10001','10001','01110','10001','10001','01110'),
 '9':('01110','10001','10001','01111','00001','00001','01110'),
 'A':('01110','10001','10001','11111','10001','10001','10001'),
 'B':('11110','10001','10001','11110','10001','10001','11110'),
 'C':('01111','10000','10000','10000','10000','10000','01111'),
 'D':('11110','10001','10001','10001','10001','10001','11110'),
 'E':('11111','10000','10000','11110','10000','10000','11111'),
 'F':('11111','10000','10000','11110','10000','10000','10000'),
 'G':('01111','10000','10000','10111','10001','10001','01111'),
 'H':('10001','10001','10001','11111','10001','10001','10001'),
 'I':('11111','00100','00100','00100','00100','00100','11111'),
 'J':('00111','00010','00010','00010','10010','10010','01100'),
 'K':('10001','10010','10100','11000','10100','10010','10001'),
 'L':('10000','10000','10000','10000','10000','10000','11111'),
 'M':('10001','11011','10101','10101','10001','10001','10001'),
 'N':('10001','11001','10101','10011','10001','10001','10001'),
 'O':('01110','10001','10001','10001','10001','10001','01110'),
 'P':('11110','10001','10001','11110','10000','10000','10000'),
 'Q':('01110','10001','10001','10001','10101','10010','01101'),
 'R':('11110','10001','10001','11110','10100','10010','10001'),
 'S':('01111','10000','10000','01110','00001','00001','11110'),
 'T':('11111','00100','00100','00100','00100','00100','00100'),
 'U':('10001','10001','10001','10001','10001','10001','01110'),
 'V':('10001','10001','10001','10001','10001','01010','00100'),
 'W':('10001','10001','10001','10101','10101','10101','01010'),
 'X':('10001','10001','01010','00100','01010','10001','10001'),
 'Y':('10001','10001','01010','00100','00100','00100','00100'),
 'Z':('11111','00001','00010','00100','01000','10000','11111'),
 # Shift, control, option, command.
 '[':('00100','01110','11111','00100','00100','00100','00000'),
 '\\':('00100','01010','10001','00000','00000','00000','00000'),
 ']':('00011','10000','01000','00100','00010','11111','00000'),
 '^':('01010','10101','01110','00100','01110','10101','01010'),
}

# A seven-pixel command key uses the full width available for four icons.
COMMAND = ('1100011','1010101','0111110','0010100','0111110','1010101','1100011')


def font_header():
    values=[]
    for code in range(32,96):
        rows=FONT.get(chr(code), FONT['?'])
        values.extend(sum((row[x]=='1') << y for y,row in enumerate(rows)) for x in range(5))
        values.append(0)
    lines=['    '+', '.join(f'0x{value:02X}' for value in values[i:i+12])+',' for i in range(0,len(values),12)]
    command = [sum((row[x]=='1') << y for y,row in enumerate(COMMAND)) for x in range(7)]
    (ROOT/'firmware/velion/velion_font.h').write_text('// Generated by oled/left_ui.py; 6 x 8 columns, ASCII 32..95.\n#pragma once\n#include "progmem.h"\nstatic const unsigned char font[] PROGMEM = {\n'+'\n'.join(lines)+'\n};\n#define VELION_COMMAND_ICON_BYTES ' + ', '.join(f'0x{b:02X}' for b in command) + '\n')
    return len(values)


HARNESS = r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define PROGMEM
#define pgm_read_byte(p) (*(const uint8_t *)(p))
static uint8_t screen[128][32];
static unsigned writes, clears;
static void oled_write_pixel(uint8_t x, uint8_t y, bool on) { if(x>=32||y>=128) abort(); screen[y][x]=on; writes++; }
static void oled_clear(void) { memset(screen,0,sizeof screen); writes++; clears++; }
#include "velion_anim.h"
#include "left_ui.h"
static int check_transitions(void) {
    left_ui_cache_t cache={0}, fresh={0};
    uint8_t saved[128][32];
    for (uint8_t step=0; step<17; step++) {
        uint8_t layer=step<6 ? step : 5, mods=step>=6 && step<=9 ? 1 << (step-6) : 0, caps=step==10, wpm=step==11 ? 72 : 0;
        bool present=step>=12 && step<16;
        uint16_t minute=present ? (step==13 ? 736 : 735) : 65535;
        uint8_t cpu=step==14 ? 100 : 32, media=step==15 ? 2 : 1;
        const char *track=step==15 ? "TRACK" : "MUSIC";
        left_ui_render(&cache,layer,mods,caps,wpm,present,minute,cpu,media,track,false);
        memcpy(saved,screen,sizeof screen);
        writes=0;
        left_ui_render(&cache,layer,mods,caps,wpm,present,minute,cpu,media,track,false);
        if(writes) return 1;
        left_ui_render(&fresh,layer,mods,caps,wpm,present,minute,cpu,media,track,true);
        if(memcmp(saved,screen,sizeof screen)) return 2;
    }
    return 0;
}
static int check_polish(void) {
    left_ui_cache_t c={0}, fresh={0};
    uint8_t absent[128][32], active[128][32];
    const char *command[7]={"1100011","1010101","0111110","0010100","0111110","1010101","1100011"};
    const char *option[7]={"00011","10000","01000","00100","00010","11111","00000"};
    left_ui_render(&c,0,0,0,0,false,65535,0,0,"     ",true);
    memcpy(absent,screen,sizeof screen);
    int errors=0;
    for(uint8_t y=0;y<32;y++) for(uint8_t x=0;x<32;x++) {
        bool expected=(velion_static[(VELION_ORB_Y+y)*4+x/8] & (0x80>>(x%8)))!=0;
        if(screen[70+y][x]!=expected) errors |= 1;
    }
    for(uint8_t y=0;y<7;y++) {
        for(uint8_t x=0;x<7;x++) if(screen[29+y][24+x]!=(command[y][x]=='1')) errors |= 2;
        for(uint8_t x=0;x<5;x++) if(screen[29+y][17+x]!=(option[y][x]=='1')) errors |= 4;
    }
    clears=0;
    left_ui_render(&c,0,8,0,0,false,65535,0,0,"     ",false);
    memcpy(active,screen,sizeof screen);
    for(uint8_t y=0;y<8;y++) for(uint8_t x=0;x<8;x++) if(active[29+y][24+x]==absent[29+y][24+x]) errors |= 8;
    left_ui_render(&c,0,0,0,0,true,735,32,1,"MUSIC",false);
    if(clears) errors |= 16;
    memcpy(active,screen,sizeof screen);
    left_ui_render(&fresh,0,0,0,0,true,735,32,1,"MUSIC",true);
    if(memcmp(active,screen,sizeof screen)) errors |= 32;
    clears=0;
    left_ui_render(&c,0,0,0,0,false,65535,0,0,"     ",false);
    if(clears || memcmp(absent,screen,sizeof screen)) errors |= 64;
    writes=0;
    left_ui_render(&c,0,0,0,0,false,65535,0,0,"     ",false);
    if(writes) errors |= 128;
    if(errors) fprintf(stderr,"polish checks failed (bitmask %d)\n", errors);
    return errors != 0;
}
int main(int argc, char **argv) {
    if(argc == 1) { int a=check_transitions(), b=check_polish(); return a || b; }
    if(argc != 8) return 2;
    left_ui_cache_t c={0};
    uint8_t layer=atoi(argv[1]), mods=atoi(argv[2]), caps=atoi(argv[3]), wpm=atoi(argv[4]);
    uint8_t present=atoi(argv[5]);
    uint16_t minutes=atoi(argv[6]);
    uint8_t cpu=atoi(argv[7]);
    left_ui_render(&c,layer,mods,caps,wpm,present,minutes,cpu,1,"MUSIC",true);
    writes=0;
    left_ui_render(&c,layer,mods,caps,wpm,present,minutes,cpu,1,"MUSIC",false);
    if(writes) return 3;
    return fwrite(screen,1,sizeof screen,stdout)==sizeof screen ? 0 : 4;
}
'''


def main():
    size=font_header()
    # QMK's progmem header is replaced only in this temporary host harness.
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)
        (path/'progmem.h').write_text('#pragma once\n')
        (path/'preview.c').write_text(HARNESS)
        exe=path/'preview'
        subprocess.run(['cc','-std=c99','-Wall','-Wextra','-Werror','-I',str(path),'-I',str(ROOT/'firmware/velion'),'-I',str(ROOT/'oled'),str(path/'preview.c'),'-o',str(exe)],check=True)
        subprocess.run([str(exe)], check=True)
        states=((0,0,0,0,0,65535,0),(1,8,0,0,1,735,32),(4,0,0,72,1,735,32),(5,0,1,0,1,735,32))
        images=[]
        for state in states:
            data=subprocess.check_output([str(exe),*(str(n) for n in state)])
            assert len(data)==4096
            images.append([list(data[y*32:(y+1)*32]) for y in range(128)])
        write_preview(ROOT/'oled/left_preview.png',images,scale=8)
    print(f'OK: font {size} bytes; four firmware-rendered previews; incremental transitions match fresh draws')


if __name__=='__main__': main()
