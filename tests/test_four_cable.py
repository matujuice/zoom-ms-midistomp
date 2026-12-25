"""Run the mixer and record 50 settings on the host. The fake effect sums L and R,
reads the dry input and can send to the direct output like a bypassed LineSel."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

MIX = Path(__file__).resolve().parents[1] / "asm/mixer"
HOST = {"DRY", "STATE0", "F", "S", "A", "T", "ACC", "FX_TABLE", "SLOT_VAR", "MS_ON", "DIAG_MAGIC"}

HARNESS = r"""
#include <assert.h>
#include <string.h>
static unsigned ram[512];
#include "chain.h"

#define __cregister
volatile unsigned TSCL;
#define _rcpsp(x) (1.0f / (x))
#define STATE0 ((unsigned char *)ram)
#define MS_ON 0
#define DIAG_MAGIC 0
#define PACK_HOOK(rec, words) (rec[23] &= 0x61)
#define UNPACK_HOOK(words, rec) ((void)0)
static float DRY[8], F[16], S[16], A[16], T[16], ACC[16];
static int SLOT_VAR, seen[6], direct;
static float dry_seen[6], factor[6];

void perf_block(void) {}

static void effect(void *state)
{
    int i, s = SLOT_VAR;
    seen[s]++;
    dry_seen[s] = DRY[0];
    for (i = 0; i < 8; i++) {
        float m = (F[i] + F[i + 8]) * 0.5f;
        if (direct && (s == 0 || s == 5)) m = DRY[i];
        F[i] = F[i + 8] = m * factor[s];
        if (direct && s == 5) {
            ACC[i] += m;
            ACC[i + 8] += m;
            F[i] = F[i + 8] = 0;
        }
    }
}
static void (*FX_TABLE[6])(void *) = {effect, effect, effect, effect, effect, effect};

@SETTINGS@
@ENGINE@

static void block(float l, float r)
{
    int i;
    for (i = 0; i < 8; i++) {
        F[i] = l;
        F[i + 8] = r;
    }
    engine_run();
}

static void settings(void)
{
    unsigned char rec[24] = {0};
    int input, idle, pre, bits;
    for (input = 0; input < 3; input++)
        for (idle = 0; idle < 5; idle++)
            for (pre = 0; pre < 2; pre++)
                for (bits = 0; bits < 256; bits++) {
                    rec[23] = bits;
                    PEDAL = input;
                    IDLE = idle;
                    SERIAL_PRE = pre;
                    settings_pack(rec, 0);
                    assert((rec[23] & 0x61) == (bits & 0x61));
                    if (!pre)    /* old MONO and STEREO records and the original 4CM setting */
                        assert(rec[23] == ((bits & 0x61) | (idle << 1) | (input == 2 ? 0x90 : input << 7)));
                    PEDAL = IDLE = SERIAL_PRE = 0;
                    settings_unpack(0, rec);
                    assert(PEDAL == input && IDLE == idle && SERIAL_PRE == pre);
                }
}

/* Check both directions on every layout. The same engine state carries
 * across mode changes, as on a CC turn or patch load. */
static void isolation(int mode, int out, int pre)
{
    int i;
    LIVE[S_MODE] = mode;
    LIVE[S_OUT] = out;
    SERIAL_PRE = pre;
    assert(eff_mode() == mode && eff_out() == (mode == 2 ? 2 : out));
    memset(seen, 0, sizeof seen);
    block(0, 0.25f);
    for (i = 0; i < 8; i++) {
        assert(F[i] == 0 && F[i + 8] > 0);
        if (!direct) assert(F[i + 8] == 0.25f);
    }
    for (i = 0; i < 6; i++) {
        int send = mode == 0 ? pre : mode == 2 ? LAYOUT[i] <= BUS_A : LAYOUT[i] == PRE;
        assert(seen[i] == 1 && dry_seen[i] == (send ? 0 : 0.25f));
    }
    block(0.125f, 0);
    for (i = 0; i < 8; i++) {
        assert(F[i] == 0.125f && F[i + 8] == 0);
        assert(DRY[i] == 0.375f);
    }
    assert(LIVE[S_MODE] == mode && LIVE[S_OUT] == out);
}

/* Let the gain ramps settle after a mode or crossfade change. */
static void check_level(float l, float r, float send, float ret)
{
    int i;
    for (i = 0; i < 80; i++) block(l, r);
    assert(F[0] > send - 0.00001f && F[0] < send + 0.00001f);
    assert(F[8] > ret - 0.00001f && F[8] < ret + 0.00001f);
}

static void crossfade(void)
{
    int i, out, curve, x;
    LIVE[S_MODE] = 1;
    for (i = 0; i < 6; i++) LAYOUT[i] = POST;
    LAYOUT[0] = BUS_A;
    LAYOUT[1] = BUS_B;
    for (out = 0; out < 3; out++) {
        LIVE[S_OUT] = out;
        for (curve = 0; curve < 3; curve++) {
            LIVE[S_CURVE] = curve;
            for (x = 0; x <= 100; x++) {
                LIVE[S_XF] = x;
                check_level(0.125f, 0.25f, 0.125f, 0.25f);
            }
        }
    }
    LIVE[S_CURVE] = 1;
    LIVE[S_XF] = 25;    /* DJ: A:B = 2:1 */
    LIVE[S_MA] = 50;
    for (out = 0; out < 3; out++) {
        LIVE[S_OUT] = out;
        check_level(0, 0.375f, 0, out == 2 ? 0.28125f : 0.25f);
    }
    LIVE[S_MA] = 100;
    LIVE[S_XF] = 50;
    for (i = 0; i < 2; i++) {
        PEDAL = i;
        for (out = 0; out < 2; out++) {
            LIVE[S_OUT] = out;
            for (curve = 0; curve < 3; curve++) {
                float level = curve ? 0.5f : 0.34375f;
                LIVE[S_CURVE] = curve;
                check_level(0.25f, 0.25f, level, level);
            }
        }
    }
}

static void levels(void)
{
    int i, mode, pre;
    direct = 0;
    for (i = 0; i < 6; i++) LAYOUT[i] = i < 3 ? i : POST;
    for (i = 0; i < 4; i++) factor[i] = 0.5f;    /* one half-gain slot per zone */
    LIVE[S_OUT] = 0;
    for (mode = 0; mode < 4; mode++)
        for (pre = 0; pre < 2; pre++) {
            SERIAL_PRE = pre;
            LIVE[S_MODE] = mode;
            block(0.25f, 0.5f);
            if (!mode) assert(F[0] == (pre ? 0.015625f : 0.25f) && F[8] == (pre ? 0.5f : 0.03125f));
            if (mode == 1) assert(F[0] == 0.125f && F[8] == 0.125f);
            if (mode == 2) assert(F[0] == 0.0625f && F[8] == 0.125f);
            if (mode == 3) assert(F[0] == 0.125f && F[8] == 0.0625f);
        }
    LIVE[S_MODE] = 1;
    LIVE[S_SOLO] = LIVE[S_MUTEA] = LIVE[S_PHASE] = 1;
    for (i = 0; i < 100; i++) block(0, 0.5f);    /* let the gains settle: solo A beats mute */
    assert(F[0] == 0 && F[8] > 0.0624f && F[8] < 0.0626f);
}

int main(int argc, char **argv)
{
    int i, layout, mode, out, pre;
    if (!strcmp(argv[1], "settings")) {
        settings();
        return 0;
    }
    PEDAL = INPUT_4CM;
    LIVE[S_IN] = LIVE[S_INR] = LIVE[S_RA] = LIVE[S_RB] = 100;
    LIVE[S_MA] = LIVE[S_MB] = LIVE[S_MASTER] = LIVE[S_MR] = 100;
    LIVE[S_SEND] = LIVE[S_XF] = 50;
    LIVE[S_CURVE] = 1;
    for (i = 0; i < 6; i++) factor[i] = 1;
    for (i = 0; i < 8; i++) {
        G[i] = 1;
        DRY[i] = 0.375f;
    }
    MASTER_G = 1;
    if (!strcmp(argv[1], "crossfade")) {
        crossfade();
        return 0;
    }
    if (!strcmp(argv[1], "levels")) {
        levels();
        return 0;
    }
    for (layout = 0; layout < 4096; layout++) {
        for (i = 0; i < 6; i++) LAYOUT[i] = (layout >> (2 * i)) & 3;
        for (mode = 0; mode < 4; mode++)
            for (out = 0; out < 3; out++)
                for (direct = 0; direct < 2; direct++)
                    for (pre = 0; pre < 2; pre++) isolation(mode, out, pre);
    }
    direct = 0;
    PEDAL = 1;
    LIVE[S_MODE] = 0;
    block(0.125f, 0);
    assert(F[0] == 0.0625f && F[8] == 0.0625f);
    LIVE[S_MODE] = 2;
    PEDAL = 0;
    assert(eff_mode() == 1);
    return 0;
}
"""


@pytest.fixture(scope="module")
def exe(tmp_path_factory):
    cc = shutil.which("clang") or shutil.which("gcc")
    if not cc:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("four_cable")
    header = (MIX / "chain.h").read_text()
    (d / "chain.h").write_text(re.sub(r"^#define MIXER_BASE .*", "#define MIXER_BASE ((unsigned char *)ram)",
                                     header, flags=re.M))
    engine = (MIX / "engine.c").read_text()
    engine = re.sub(r"^#define (%s) .*" % "|".join(HOST), "", engine, flags=re.M)
    settings = (MIX / "pedal_in.c").read_text()
    settings = settings[settings.index("/* Record 50 byte 23"):]
    src = d / "four.c"
    src.write_text(HARNESS.replace("@SETTINGS@", settings).replace("@ENGINE@", engine))
    out = d / "four.exe"
    subprocess.run([cc, "-std=c99", "-O2", str(src), "-o", str(out)], check=True)
    return out


@pytest.mark.parametrize("case", ["settings", "isolation", "levels", "crossfade"])
def test_four_cable(exe, case):
    subprocess.run([str(exe), case], check=True)
