#!/usr/bin/env python3
"""
Bloodlite launch film - original soundtrack generator (synthesis only).

44.000 s / 48 kHz / stereo / 120 BPM / 4/4 / 22 bars (88 beats).
Everything is synthesized with numpy + scipy: no samples, no network.

Usage:
    python3 make_soundtrack.py            # master WAV + stems + MP3 + AAC + QA
    python3 make_soundtrack.py --png      # ... plus the visual analysis sheet (matplotlib)
    python3 make_soundtrack.py --no-stems --no-mp3 --no-aac

Outputs (next to this script):
    bloodlite-launch.wav           24-bit PCM stereo master, 2,112,000 samples
    stems/*.wav                    24-bit mastered stems (drums, bass, harmony, melody, fx);
                                   they share the master chain and sum back to the master
    bloodlite-launch-preview.mp3   320 kbps MP3 review encode
    bloodlite-launch-aac.m4a       AAC-LC 256 kbps, 48 kHz stereo, faststart
    bloodlite-launch-analysis.png  waveform / spectrogram / short-term loudness (with --png)
"""
from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
import time
import wave

import numpy as np
from scipy import ndimage, signal

# ----------------------------------------------------------------------------
# Global constants
# ----------------------------------------------------------------------------
SR = 48000
BPM = 120.0
BEAT = 60.0 / BPM            # 0.5 s
BAR = 4.0 * BEAT             # 2.0 s
DUR = 44.0
N = int(round(DUR * SR))     # 2,112,000 samples
SEED = 20270101
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_WAV = os.path.join(HERE, "bloodlite-launch.wav")
OUT_MP3 = os.path.join(HERE, "bloodlite-launch-preview.mp3")
OUT_M4A = os.path.join(HERE, "bloodlite-launch-aac.m4a")
STEM_DIR = os.path.join(HERE, "stems")
TARGET_LUFS = -16.0
TP_CEILING_DB = -1.9         # internal target, spec limit is -1.5 dBTP

# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------

def hz(midi):
    """Equal-tempered MIDI note -> Hz (A4 = 440)."""
    return 440.0 * 2.0 ** ((np.asarray(midi, dtype=float) - 69.0) / 12.0)


def db2lin(db):
    return 10.0 ** (db / 20.0)


def lin2db(x):
    return 20.0 * np.log10(np.maximum(np.abs(x), 1e-15))


def rc_in(n):
    """Raised-cosine 0 -> 1 (exact endpoints)."""
    if n <= 1:
        return np.ones(max(n, 0))
    return 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / (n - 1))


def fade_tail(x, n):
    n = int(min(n, x.shape[-1]))
    if n > 1:
        x[..., -n:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(n) / (n - 1))
    return x


def fade_head(x, n):
    n = int(min(n, x.shape[-1]))
    if n > 1:
        x[..., :n] *= rc_in(n)
    return x


def peak_norm(x, peak=1.0):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def place(buf, sig, t, gain=1.0, pan=0.0):
    """Add `sig` (mono (n,) or stereo (2,n)) into stereo buffer (2,N) at time t."""
    i0 = int(round(t * SR))
    if i0 >= N:
        return
    if i0 < 0:
        sig = sig[..., -i0:]
        i0 = 0
    if sig.ndim == 1:
        gl = math.cos((pan + 1.0) * math.pi / 4.0)
        gr = math.sin((pan + 1.0) * math.pi / 4.0)
        L = sig * (gl * gain)
        R = sig * (gr * gain)
    else:
        if pan > 0:
            bl, br = math.cos(pan * math.pi / 2.0), 1.0
        elif pan < 0:
            bl, br = 1.0, math.cos(-pan * math.pi / 2.0)
        else:
            bl = br = 1.0
        L = sig[0] * (bl * gain)
        R = sig[1] * (br * gain)
    n = len(L)
    end = min(N, i0 + n)
    if end <= i0:
        return
    if i0 + n > N:  # truncated: fade the cut so nothing clicks
        cut = end - i0
        L = L[:cut].copy()
        R = R[:cut].copy()
        fade_tail(L, min(int(0.01 * SR), cut))
        fade_tail(R, min(int(0.01 * SR), cut))
    buf[0, i0:end] += L[: end - i0]
    buf[1, i0:end] += R[: end - i0]


# ----------------------------------------------------------------------------
# Noise pools (pre-filtered, sliced randomly for hats / claps / ticks)
# ----------------------------------------------------------------------------
class NoisePools:
    def __init__(self, rng):
        self.rng = rng
        n = SR * 5
        white = rng.standard_normal(n)

        def bp(x, lo, hi, order=2):
            sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
            return signal.sosfilt(sos, x)

        def hp(x, fc, order=2):
            sos = signal.butter(order, fc, btype="high", fs=SR, output="sos")
            return signal.sosfilt(sos, x)

        self.pools = {
            "hat": hp(bp(white, 5200, 13500), 6500),
            "hat_open": hp(bp(white, 4500, 12500), 5600),
            "shaker": bp(white, 4800, 9800, 2),
            "tamb": bp(white, 5600, 11500, 2),
            "clap": bp(white, 950, 4300, 2),
            "clap_hi": bp(white, 2600, 7400, 2),
            "snare": bp(white, 1400, 5600, 2),
            "click": hp(bp(white, 2200, 9000), 2000),
            "wood": bp(white, 700, 3200, 2),
            "air": bp(white, 2000, 9000, 2),
        }

    def get(self, name, n):
        p = self.pools[name]
        i = int(self.rng.integers(0, len(p) - n - 1))
        return p[i:i + n].copy()


# ----------------------------------------------------------------------------
# Instruments (all return numpy arrays; stereo is shape (2, n))
# ----------------------------------------------------------------------------

def make_kick(rng, f_start=165.0, f_end=47.0, pitch_tau=0.030, amp_tau=0.155,
              click=0.32, drive=1.25, dur=0.52, second=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f_end + (f_start - f_end) * np.exp(-t / pitch_tau)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / amp_tau)
    body += second * np.sin(2.0 * ph + 0.35) * np.exp(-t / (amp_tau * 0.45))
    body = np.tanh(body * drive) / np.tanh(drive)
    nc = int(0.012 * SR)
    tc = np.arange(nc) / SR
    ck = 0.62 * np.exp(-tc / 0.0017) * rng.standard_normal(nc)
    ck += 0.45 * np.sin(2.0 * np.pi * 2400.0 * tc) * np.exp(-tc / 0.0022)
    sos = signal.butter(2, 1300, btype="high", fs=SR, output="sos")
    ck = signal.sosfilt(sos, ck)
    ck[: int(0.0002 * SR)] *= rc_in(int(0.0002 * SR))
    out = body
    out[:nc] += click * ck
    fade_head(out, int(0.0004 * SR))
    fade_tail(out, int(0.03 * SR))
    return peak_norm(out)


def make_soft_kick(rng, f_start=120.0, f_end=48.0, amp_tau=0.115, click=0.10):
    return make_kick(rng, f_start=f_start, f_end=f_end, pitch_tau=0.028,
                     amp_tau=amp_tau, click=click, drive=1.05, dur=0.42, second=0.08)


def make_sub_bass(freq, dur, amp=1.0, drive=1.8, sub_mix=1.0, mid_mix=0.45,
                  mid_cut=520.0, attack=0.006, release=0.06, decay=None,
                  sustain=0.85, glide_from=None, glide_tau=0.035):
    """Warm 808-ish sub bass with a filtered mid layer for small speakers."""
    n = int((dur + release) * SR)
    t = np.arange(n) / SR
    if glide_from is not None:
        f = freq + (glide_from - freq) * np.exp(-t / glide_tau)
        ph = 2.0 * np.pi * np.cumsum(f) / SR
    else:
        ph = 2.0 * np.pi * freq * t
    sub = np.sin(ph) + 0.10 * np.sin(2.0 * ph + 0.2)
    K = int(min(30, max(2, mid_cut * 4.0 / freq)))
    k = np.arange(2, K + 1, dtype=float)
    a = (1.0 / k) / (1.0 + (k * freq / mid_cut) ** 2.0)
    mid = np.sin(ph[:, None] * k[None, :] + 0.15 * k[None, :]) @ a
    mid = mid / (np.max(np.abs(mid)) + 1e-12)
    env = np.ones(n)
    na = int(attack * SR)
    env[:na] = rc_in(na)
    if decay is not None:
        env *= sustain + (1.0 - sustain) * np.exp(-t / decay)
    nd = int(dur * SR)
    nr = n - nd
    if nr > 0:
        env[nd:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(nr) / max(nr - 1, 1))
    pre = env * (sub_mix * sub + mid_mix * mid)
    sig = np.tanh(pre * drive) / np.tanh(drive)
    sig = peak_norm(sig)
    return sig * amp


def make_sub_swell(freq, dur, amp=0.3, attack=0.5, release=0.35, pulse_hz=2.0,
                   pulse_depth=0.18):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ph = 2.0 * np.pi * freq * t
    tone = np.sin(ph) + 0.22 * np.sin(2.0 * ph + 0.4) + 0.08 * np.sin(3.0 * ph + 0.9)
    env = np.ones(n)
    na = int(attack * SR)
    env[:na] = rc_in(na)
    nr = int(release * SR)
    env[-nr:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(nr) / max(nr - 1, 1))
    env *= 1.0 - pulse_depth * (0.5 + 0.5 * np.cos(2.0 * np.pi * pulse_hz * t))
    return tone * env * amp


def _pluck_voice(f, t, t_local, decay, bright, fm_ratio, fm_idx, fm_tau, body, phase0):
    ph = 2.0 * np.pi * f * t + phase0
    idx = fm_idx * bright * np.exp(-t_local / fm_tau)
    s = np.sin(ph + idx * np.sin(fm_ratio * ph + 0.25))
    s += body * np.sin(2.0 * ph + 0.6) * np.exp(-t_local / (decay * 0.45))
    return s


def make_pluck(rng, pools, freq, dur=0.30, decay=0.11, bright=1.0, amp=1.0,
               chorus=0.0012, fm_ratio=2.0, fm_idx=1.5, fm_tau=0.016, body=0.22,
               noise=0.35, phase0=None):
    """Glassy FM pluck: strong centered voice + soft detuned stereo satellites + pick transient."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    if phase0 is None:
        phase0 = float(rng.uniform(0, 2.0 * np.pi))
    common = _pluck_voice(freq, t, t, decay, bright, fm_ratio, fm_idx, fm_tau, body, phase0)
    left = _pluck_voice(freq * (1.0 - chorus), t, t, decay, bright, fm_ratio, fm_idx, fm_tau, body, phase0 + 0.25)
    right = _pluck_voice(freq * (1.0 + chorus), t, t, decay, bright, fm_ratio, fm_idx, fm_tau, body, phase0 - 0.25)
    L = 0.85 * common + 0.42 * left
    R = 0.85 * common + 0.42 * right
    # higher glass shimmer partial (dies fast)
    shimmer = 0.10 * np.sin(2.0 * np.pi * freq * 3.0 * t + phase0) * np.exp(-t / (decay * 0.3))
    L += shimmer
    R += shimmer
    env = (1.0 - np.exp(-t / 0.0010)) * np.exp(-t / decay)
    L *= env
    R *= env
    # pick / air transient
    nt = min(n, int(0.03 * SR))
    tr = pools.get("click", nt) * np.exp(-np.arange(nt) / SR / 0.0025) * noise
    L[:nt] += tr
    R[:nt] += tr
    sig = np.stack([L, R])
    fade_head(sig, int(0.0005 * SR))
    fade_tail(sig, int(min(0.012 * SR, n * 0.25)))
    return peak_norm(sig) * amp


def make_chime(rng, freq, dur=1.5, decay=0.48, amp=1.0, bright=1.0, chorus=0.0012,
               inharm=1.0, shimmer=0.0):
    """Glass/bell chime with slightly inharmonic partials."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    partials = [(1.0, 1.0, 1.0), (2.0, 0.30, 0.72), (2.76 * inharm, 0.20 * bright, 0.52),
                (4.10 * inharm, 0.09 * bright, 0.36), (5.43 * inharm, 0.05 * bright, 0.26),
                (6.9 * inharm, 0.028 * bright, 0.18)]

    def voice(f, pshift=0.0):
        s = np.zeros(n)
        for mult, a, dm in partials:
            fr = f * mult
            if fr > 15500.0:
                continue
            s += a * np.sin(2.0 * np.pi * fr * t + 0.3 * mult + pshift) * np.exp(-t / (decay * dm))
        # glassy strike (short FM)
        ph = 2.0 * np.pi * f * t + pshift
        s += 0.45 * np.sin(ph + 0.9 * np.exp(-t / 0.022) * np.sin(3.0 * ph + 0.4)) * np.exp(-t / (decay * 1.25))
        return s

    common = voice(freq)
    L = 0.88 * common + 0.40 * voice(freq * (1.0 - chorus), 0.2)
    R = 0.88 * common + 0.40 * voice(freq * (1.0 + chorus), -0.2)
    if shimmer > 0:
        sh = shimmer * np.sin(2.0 * np.pi * freq * 4.0 * t) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 6.0 * t)) * np.exp(-t / (decay * 0.9))
        L += sh
        R += 0.6 * sh
    env = (1.0 - np.exp(-t / 0.0018))
    sig = np.stack([L * env, R * env])
    fade_tail(sig, int(min(0.03 * SR, n * 0.25)))
    return peak_norm(sig) * amp


def _pad_voice(f, t, k, cutoff, p, phases):
    a = (1.0 / k ** p) * np.exp(-(k * f / cutoff) ** 1.35)
    arg = 2.0 * np.pi * f * t[:, None] * k[None, :] + phases[None, :]
    return np.sin(arg) @ a


def make_pad(rng, midis, dur, attack=0.08, release=0.3, cutoff=1500.0,
             cutoff_end=None, p=1.15, detune_cents=5.5, width=0.72, air=0.1,
             fmax=13500.0):
    """Airy additive pad. Returns stereo signal with unit RMS over its sustain."""
    n = int((dur + release) * SR)
    t = np.arange(n) / SR
    if cutoff_end is None:
        cutoff_end = cutoff
    cross = abs(cutoff_end - cutoff) > 1.0
    if cross:
        x = np.clip(t / max(dur, 1e-3), 0.0, 1.0)
        blend = x * x * (3.0 - 2.0 * x)
    L = np.zeros(n)
    R = np.zeros(n)
    for m in midis:
        f0 = float(hz(m))
        ws = width * min(1.0, max(0.12, (f0 / 210.0) ** 1.0))
        K = int(min(44, max(1, fmax / f0)))
        k = np.arange(1, K + 1, dtype=float)
        phases = (0.37 * k + 0.11 * m) % (2.0 * np.pi)
        for det, pan in ((-detune_cents, -ws), (0.0, 0.0), (detune_cents, ws)):
            fv = f0 * 2.0 ** (det / 1200.0)
            if cross:
                v_d = _pad_voice(fv, t, k, cutoff, p, phases)
                v_b = _pad_voice(fv, t, k, cutoff_end, p, phases)
                v = v_d * (1.0 - blend) + v_b * blend
            else:
                v = _pad_voice(fv, t, k, cutoff, p, phases)
            if fv < 150.0:
                gl, gr = 0.7071, 0.7071
            else:
                ang = (pan + 1.0) * math.pi / 4.0
                gl, gr = math.cos(ang), math.sin(ang)
            L += gl * v
            R += gr * v
    # airy top layer: quiet octave-up sines with slow shimmer, slightly decorrelated
    if air > 0:
        for i, m in enumerate(midis[-3:]):
            fa = float(hz(m + 24))
            if fa > 9000.0:
                fa = float(hz(m + 12))
            ph = float(rng.uniform(0, 2 * np.pi))
            lfo = 0.72 + 0.28 * np.sin(2.0 * np.pi * (0.55 + 0.17 * i) * t + ph)
            v_l = np.sin(2.0 * np.pi * fa * t + ph) * lfo
            v_r = np.sin(2.0 * np.pi * fa * 1.0025 * t + ph * 1.3) * lfo
            L += 0.5 * air * v_l
            R += 0.5 * air * v_r
    # envelope
    env = np.ones(n)
    na = int(min(attack * SR, n * 0.6))
    env[:na] = rc_in(na)
    nr = int(min(release * SR, n * 0.6))
    env[n - nr:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(nr) / max(nr - 1, 1))
    sig = np.stack([L * env, R * env])
    # unit RMS over the sustain region -> level is controlled by the caller's rms arg
    s0 = int(0.15 * dur * SR)
    s1 = max(s0 + 100, int(0.85 * dur * SR))
    rms = math.sqrt(float(np.mean(sig[:, s0:s1] ** 2)) + 1e-15)
    sig = sig / rms
    fade_head(sig, int(0.002 * SR))
    fade_tail(sig, int(min(0.01 * SR, n * 0.1)))
    return sig


# ---- drums -----------------------------------------------------------------

def make_closed_hat(pools, amp=1.0, decay=0.017, dur=0.11):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.00045)) * np.exp(-t / decay)
    v = pools.get("hat", n) * env
    fade_tail(v, int(0.008 * SR))
    return peak_norm(v) * amp


def make_open_hat(pools, amp=1.0, decay=0.07, dur=0.32):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.0006)) * np.exp(-t / decay)
    v = pools.get("hat_open", n) * env
    fade_tail(v, int(0.03 * SR))
    return peak_norm(v) * amp


def make_shaker(pools, amp=1.0, decay=0.032, dur=0.14):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.006)) * np.exp(-t / decay)
    v = pools.get("shaker", n) * env
    fade_tail(v, int(0.015 * SR))
    return peak_norm(v) * amp


def make_tamb(pools, amp=1.0, decay=0.04, dur=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.001)) * np.exp(-t / decay)
    v = pools.get("tamb", n) * env
    fade_tail(v, int(0.02 * SR))
    return peak_norm(v) * amp


def make_clap(pools, rng, amp=1.0, decay=0.07, body=0.22, pitch=1.0, dur=None, top=0.36):
    if dur is None:
        dur = 0.04 + decay * 7.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.zeros(n)
    for off, a, tau in ((0.0, 0.50, 0.006), (0.0095, 0.62, 0.006),
                        (0.020, 0.82, 0.008), (0.030, 1.0, decay)):
        i0 = int(off * SR)
        if i0 >= n:
            continue
        env[i0:] = np.maximum(env[i0:], a * np.exp(-t[: n - i0] / tau))
    common = pools.get("clap", n)
    ind_l = pools.get("clap", n)
    ind_r = pools.get("clap", n)
    hi_c = pools.get("clap_hi", n)
    hi_l = pools.get("clap_hi", n)
    hi_r = pools.get("clap_hi", n)
    body_w = (0.62 * np.sin(2.0 * np.pi * 192.0 * pitch * t) +
              0.28 * np.sin(2.0 * np.pi * 318.0 * pitch * t + 0.5)) * np.exp(-t / (0.032 / max(pitch, 0.7)))
    L = (0.85 * common + 0.50 * ind_l) * env + top * (0.85 * hi_c + 0.50 * hi_l) * env + body * body_w
    R = (0.85 * common + 0.50 * ind_r) * env + top * (0.85 * hi_c + 0.50 * hi_r) * env + body * body_w
    sig = np.stack([L, R])
    fade_head(sig, int(0.0004 * SR))
    fade_tail(sig, int(0.02 * SR))
    return peak_norm(sig) * amp


def make_snare(pools, amp=1.0, decay=0.045, pitch=1.0):
    """Tight snare for the build roll."""
    dur = 0.03 + decay * 6.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (1.0 - np.exp(-t / 0.0005)) * np.exp(-t / decay)
    common = pools.get("snare", n)
    il = pools.get("snare", n)
    ir = pools.get("snare", n)
    body_w = (0.6 * np.sin(2.0 * np.pi * 205.0 * pitch * t) +
              0.3 * np.sin(2.0 * np.pi * 330.0 * pitch * t + 0.3)) * np.exp(-t / 0.035)
    L = (0.85 * common + 0.5 * il) * env + 0.35 * body_w
    R = (0.85 * common + 0.5 * ir) * env + 0.35 * body_w
    sig = np.stack([L, R])
    fade_tail(sig, int(0.012 * SR))
    return peak_norm(sig) * amp


def make_tick_ping(rng, freq, amp=1.0, decay=0.012, partial=0.25, click=0.5,
                   dur=None, click_decay=0.0012):
    """Short sine ping with a tiny noise click (UI / clock tick)."""
    if dur is None:
        dur = max(0.05, decay * 7.0)
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2.0 * np.pi * freq * t) + partial * np.sin(2.0 * np.pi * freq * 2.02 * t + 0.3) * np.exp(-t / (decay * 0.5))
    s *= (1.0 - np.exp(-t / 0.0005)) * np.exp(-t / decay)
    nc = min(n, int(0.02 * SR))
    tc = np.arange(nc) / SR
    ck = np.zeros(nc)
    ck += 0.7 * rng.standard_normal(nc) * np.exp(-tc / click_decay)
    sos = signal.butter(2, 2500, btype="high", fs=SR, output="sos")
    ck = signal.sosfilt(sos, ck)
    ck[: int(0.0002 * SR)] *= rc_in(int(0.0002 * SR))
    s[:nc] += click * ck
    fade_tail(s, int(0.006 * SR))
    return peak_norm(s) * amp


def make_snap_thump(rng, amp=1.0, freq=68.0, decay=0.055):
    """Low thump used under snaps / accents."""
    dur = 0.04 + decay * 6
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1.0 + 0.9 * np.exp(-t / 0.018))
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t / decay)
    s = np.tanh(s * 1.5) / np.tanh(1.5)
    fade_head(s, int(0.0005 * SR))
    fade_tail(s, int(0.02 * SR))
    return peak_norm(s) * amp


# ---- time-varying filters for risers / whooshes ---------------------------

def svf_bandpass(x, fc, qinv):
    """Chamberlin state-variable band-pass with per-sample cutoff (pure python)."""
    xl = np.asarray(x, dtype=float).tolist()
    fcl = np.asarray(fc, dtype=float).tolist()
    n = len(xl)
    out = [0.0] * n
    low = 0.0
    band = 0.0
    sin = math.sin
    pi = math.pi
    sr = SR
    for i in range(n):
        f = 2.0 * sin(pi * fcl[i] / sr)
        high = xl[i] - low - qinv * band
        band += f * high
        low += f * band
        out[i] = band
    return np.asarray(out)


def make_riser(rng, dur, f0=300.0, f1=6000.0, q=1.4, curve=2.0,
               pitch_from=None, pitch_to=None, pitch_amp=0.28, pitch_trem=(4.0, 12.0),
               revcym=0.0, end_fade=0.008, fcurve=0.9):
    """Stereo noise riser (band-pass sweep) + optional pitched glide + reverse cymbal."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = t / dur
    fc = f0 * (f1 / f0) ** (x ** fcurve)
    env = x ** curve
    L = svf_bandpass(rng.standard_normal(n), fc, 1.0 / q) * env
    R = svf_bandpass(rng.standard_normal(n), fc, 1.0 / q) * env
    out = np.stack([L, R])
    if pitch_from is not None and pitch_to is not None:
        trem = 0.6 + 0.4 * np.sin(2.0 * np.pi * np.cumsum(pitch_trem[0] + (pitch_trem[1] - pitch_trem[0]) * x) / SR)
        for ch, cents in ((0, -5.0), (1, 5.0)):
            fr = pitch_from * (pitch_to / pitch_from) ** (x ** 1.25) * 2.0 ** (cents / 1200.0)
            ph = 2.0 * np.pi * np.cumsum(fr) / SR + 0.4 * ch
            tone = (np.sin(ph) + 0.35 * np.sin(2.0 * ph + 0.2) + 0.18 * np.sin(3.0 * ph + 0.5)
                    + 0.08 * np.sin(4.0 * ph))
            out[ch] += pitch_amp * tone * env * trem
    out = peak_norm(out, 1.0)
    fade_tail(out, int(end_fade * SR))
    fade_head(out, int(0.01 * SR))
    return out


def make_revcym(rng, dur, f_lo=4200.0, f_hi=12000.0, curve=3.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = (t / dur) ** curve
    sos = signal.butter(2, [f_lo, f_hi], btype="band", fs=SR, output="sos")
    L = signal.sosfilt(sos, rng.standard_normal(n)) * env
    R = signal.sosfilt(sos, rng.standard_normal(n)) * env
    sig = np.stack([L, R])
    fade_tail(sig, int(0.006 * SR))
    return peak_norm(sig)


def make_whoosh(rng, dur, fc0=800.0, fc1=3200.0, peak_pos=0.45, q=1.3, pan_from=-0.35, pan_to=0.35):
    """Short stereo band-pass whoosh with a skewed swell and pan motion."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = t / dur
    # triangular-ish cutoff path peaking at peak_pos
    up = np.clip(x / max(peak_pos, 1e-3), 0, 1)
    dn = np.clip((1.0 - x) / max(1.0 - peak_pos, 1e-3), 0, 1)
    path = np.where(x < peak_pos, up, dn)
    fc = fc0 * (fc1 / fc0) ** (path ** 0.9)
    env = np.sin(np.pi * np.clip(x, 0, 1) ** (0.75 if peak_pos < 0.5 else 1.3)) ** 2
    env = np.sin(np.pi * np.clip(x, 0, 1)) ** 1.6
    a = svf_bandpass(rng.standard_normal(n), fc, 1.0 / q) * env
    b = svf_bandpass(rng.standard_normal(n), fc, 1.0 / q) * env
    pan = pan_from + (pan_to - pan_from) * x
    gl = np.cos((pan + 1.0) * np.pi / 4.0) * math.sqrt(2.0)
    gr = np.sin((pan + 1.0) * np.pi / 4.0) * math.sqrt(2.0)
    out = np.stack([a * gl, b * gr])
    fade_head(out, int(0.01 * SR))
    fade_tail(out, int(0.012 * SR))
    return peak_norm(out)


def make_impact(rng, pools, amp=0.8, pitch=55.0, boom=0.6, air=0.35, air_dur=1.5,
                air_decay=0.45, thump=1.0, rev_tail=0.0):
    """Low sub boom + airy crash layer, mono low end, stereo air."""
    dur = max(0.9, air_dur)
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = pitch * (1.0 + 1.4 * np.exp(-t / 0.035)) * (0.82 + 0.18 * np.exp(-t / 0.35))
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    low = np.sin(ph) * np.exp(-t / 0.24)
    low = np.tanh(low * 1.6) / np.tanh(1.6)
    # thump noise
    nb = int(0.25 * SR)
    tb = np.arange(nb) / SR
    th = signal.sosfilt(signal.butter(2, 220, btype="low", fs=SR, output="sos"),
                        rng.standard_normal(nb)) * np.exp(-tb / 0.06)
    th = peak_norm(th)
    low[:nb] += 0.55 * thump * th
    fade_head(low, int(0.0006 * SR))
    fade_tail(low, int(0.08 * SR))
    low = peak_norm(low)
    # air layer
    na = int(air_dur * SR)
    ta = np.arange(na) / SR
    env_a = (1.0 - np.exp(-ta / 0.004)) * np.exp(-ta / air_decay)
    sos_a = signal.butter(2, [2600, 11500], btype="band", fs=SR, output="sos")
    common = signal.sosfilt(sos_a, rng.standard_normal(na)) * env_a
    il = signal.sosfilt(sos_a, rng.standard_normal(na)) * env_a
    ir = signal.sosfilt(sos_a, rng.standard_normal(na)) * env_a
    al = peak_norm(0.8 * common + 0.55 * il)
    ar = peak_norm(0.8 * common + 0.55 * ir)
    fade_tail(al, int(0.2 * SR))
    fade_tail(ar, int(0.2 * SR))
    L = boom * low
    R = boom * low
    m = min(n, na)
    L[:m] += air * al[:m]
    R[:m] += air * ar[:m]
    sig = np.stack([L, R])
    return peak_norm(sig) * amp


def make_sparkle(rng, freq, decay=0.28, bright=1.0, shimmer=0.2):
    return make_chime(rng, freq, dur=min(1.6, decay * 3.6 + 0.15), decay=decay,
                      bright=bright, chorus=0.002, inharm=1.02, shimmer=shimmer)


# ----------------------------------------------------------------------------
# Effects & timing helpers
# ----------------------------------------------------------------------------

def make_reverb_ir(rng, t60=1.8, length=2.4, predelay=0.024, lp=5200.0, hp=230.0,
                   early_boost=3.5, early_tau=0.055):
    """Synthetic plate-like reverb impulse response, unit energy per channel.

    The first ~100 ms are boosted (like dense early reflections of a plate), so
    transient events get an audible tail while continuous pads stay controlled:
    with unit-energy normalization the steady-state wet level equals the send.
    """
    n = int(length * SR)
    t = np.arange(n) / SR
    env = 10.0 ** (-3.0 * t / t60) * (1.0 + early_boost * np.exp(-t / early_tau))
    sos_lp = signal.butter(2, lp, btype="low", fs=SR, output="sos")
    sos_hp = signal.butter(2, hp, btype="high", fs=SR, output="sos")
    chans = []
    for _ in range(2):
        nz = rng.standard_normal(n) * env
        nz = signal.sosfilt(sos_hp, signal.sosfilt(sos_lp, nz))
        nz[: int(0.003 * SR)] *= rc_in(int(0.003 * SR))
        fade_tail(nz, int(0.35 * SR))
        npd = int(predelay * SR)
        nz = np.concatenate([np.zeros(npd), nz])[:n]
        e = math.sqrt(float(np.sum(nz ** 2)) + 1e-15)
        chans.append(nz / e)
    return np.stack(chans)


def apply_delay(send_stereo, rng, delay_s=0.375, taps=(0.5, 0.26, 0.13, 0.06), feedback_hp=280.0,
                feedback_lp=4500.0):
    """Ping-pong style dotted-8th delay built from shifted filtered copies."""
    mono = 0.5 * (send_stereo[0] + send_stereo[1])
    sos_hp = signal.butter(2, feedback_hp, btype="high", fs=SR, output="sos")
    sos_lp = signal.butter(2, feedback_lp, btype="low", fs=SR, output="sos")
    src = signal.sosfilt(sos_lp, signal.sosfilt(sos_hp, mono))
    # soften transients a bit more each pass
    out = np.zeros_like(send_stereo)
    for i, g in enumerate(taps):
        shift = int(round(delay_s * (i + 1) * SR))
        if shift >= N:
            break
        seg = src[: N - shift] * g
        pan = 0.55 if i % 2 == 0 else -0.55
        ang = (pan + 1.0) * math.pi / 4.0
        out[0, shift:] += math.cos(ang) * seg * math.sqrt(2.0)
        out[1, shift:] += math.sin(ang) * seg * math.sqrt(2.0)
        # progressively lowpass feedback path
        src = signal.sosfilt(sos_lp, src * 0.82)
    return out


def compute_duck_env(kick_times, depth=0.35, tau=0.10, attack=0.004, length_s=0.6):
    env = np.zeros(N)
    m = int(length_s * SR)
    t = np.arange(m) / SR
    shape = np.minimum(1.0, t / attack) * np.exp(-t / tau)
    for kt in kick_times:
        i0 = int(round(kt * SR))
        if i0 >= N:
            continue
        seg = shape[: min(m, N - i0)]
        env[i0:i0 + len(seg)] = np.maximum(env[i0:i0 + len(seg)], seg)
    return 1.0 - depth * env


# ----------------------------------------------------------------------------
# Loudness / peak measurement (ITU-R BS.1770-4)
# ----------------------------------------------------------------------------

def k_weight(x):
    b1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]
    a1 = [1.0, -1.69065929318241, 0.73248077421585]
    b2 = [1.0, -2.0, 1.0]
    a2 = [1.0, -1.99004745483398, 0.99007225036621]
    y = signal.lfilter(b1, a1, x, axis=-1)
    y = signal.lfilter(b2, a2, y, axis=-1)
    return y


def integrated_lufs(x, sr=SR):
    """x: (2, n) at 48 kHz. Returns integrated loudness (LUFS)."""
    y = k_weight(x)
    block = int(0.4 * sr)
    hop = int(0.1 * sr)
    n = y.shape[-1]
    if n < block:
        return float("-inf")
    cs = np.concatenate([np.zeros((y.shape[0], 1)), np.cumsum(y * y, axis=1)], axis=1)
    starts = np.arange(0, n - block + 1, hop)
    ms = (cs[:, starts + block] - cs[:, starts]) / block
    energy = ms.sum(axis=0)  # L + R, channel weights 1.0
    l = -0.691 + 10.0 * np.log10(np.maximum(energy, 1e-20))
    keep = l > -70.0
    if not keep.any():
        return float("-inf")
    e1 = energy[keep].mean()
    gamma_r = -0.691 + 10.0 * np.log10(max(e1, 1e-20)) - 10.0
    keep2 = keep & (l > gamma_r)
    return float(-0.691 + 10.0 * np.log10(max(energy[keep2].mean(), 1e-20)))


def momentary_lufs_at(x, t_center, window=0.4, sr=SR):
    """Short loudness snapshot (K-weighted) around t_center for arc checks."""
    y = k_weight(x)
    h = int(window * sr / 2)
    c = int(t_center * sr)
    i0 = max(0, c - h)
    i1 = min(x.shape[-1], c + h)
    if i1 - i0 < 100:
        return float("-inf")
    ms = np.mean(y[:, i0:i1] ** 2, axis=1).sum()
    return float(-0.691 + 10.0 * np.log10(max(ms, 1e-20)))


def short_term_series(x, sr=SR, win_s=3.0, hop_s=0.5):
    y = k_weight(x)
    block = int(win_s * sr)
    hop = int(hop_s * sr)
    n = y.shape[-1]
    cs = np.concatenate([np.zeros((y.shape[0], 1)), np.cumsum(y * y, axis=1)], axis=1)
    starts = np.arange(0, max(1, n - block + 1), hop)
    ms = (cs[:, starts + block] - cs[:, starts]) / block
    vals = -0.691 + 10.0 * np.log10(np.maximum(ms.sum(axis=0), 1e-20))
    return starts / sr + win_s / 2.0, vals


def true_peak_db(x, sr=SR, oversample=4):
    y = signal.resample_poly(x, oversample, 1, axis=-1)
    return float(lin2db(np.max(np.abs(y))))


def sample_peak_db(x):
    return float(lin2db(np.max(np.abs(x))))


# ----------------------------------------------------------------------------
# Song / arrangement
# ----------------------------------------------------------------------------

# Harmonic data -------------------------------------------------------------
# pad voicings (MIDI)
PADS = {
    "Am9":   [45, 52, 59, 60, 64, 67],      # A2 E3 B3 C4 E4 G4
    "Fmaj9": [41, 48, 57, 60, 64, 67],      # F2 C3 A3 C4 E4 G4
    "Cadd9": [48, 55, 62, 64, 67, 72],      # C3 G3 D4 E4 G4 C5
    "G6":    [43, 50, 59, 62, 64, 67],      # G2 D3 B3 D4 E4 G4
    "Am7":   [45, 52, 55, 60, 64, 67],      # A2 E3 G3 C4 E4 G4
    "Dm9":   [38, 45, 53, 60, 64, 69],      # D2 A2 F3 C4 E4 A4
    "Esus4": [40, 47, 52, 57, 62, 64],      # E2 B2 E3 A3 D4 E4  (E7sus4, no 3rd)
}
BASS = {"Am9": 33, "Fmaj9": 29, "Cadd9": 36, "G6": 31, "Am7": 33, "Dm9": 38, "Esus4": 28}
# arp pools (MIDI, octave 4-6)
ARP = {
    "Am9":   [69, 72, 76, 79, 83, 84],
    "Fmaj9": [65, 69, 72, 76, 79, 81],
    "Cadd9": [72, 74, 76, 79, 84, 86],
    "G6":    [67, 71, 74, 76, 79, 83],
    "Am7":   [69, 72, 76, 79, 81, 84],
}
# darker, lower arp pools for the privacy section
ARP_LOW = {
    "Am9":   [57, 64, 67, 71, 72, 76],
    "Fmaj9": [53, 60, 64, 69, 72, 76],
    "Dm9":   [62, 69, 72, 76, 77, 81],
    "Esus4": [64, 69, 71, 74, 76, 81],
}


class Song:
    def __init__(self, seed=SEED):
        self.rng = np.random.default_rng(seed)
        self.pools = NoisePools(self.rng)
        self.stems = {k: np.zeros((2, N)) for k in ("drums", "bass", "harmony", "melody", "fx")}
        self.rev = np.zeros((2, N))
        self.dly = np.zeros((2, N))
        self.kick_times = []      # every full/soft kick -> sidechain duck
        self.soft_kick_times = []

    # -- low-level adds ------------------------------------------------------
    def add(self, stem, sig, t, gain=1.0, pan=0.0, rev=0.0, dly=0.0):
        place(self.stems[stem], sig, t, gain, pan)
        if rev > 0:
            place(self.rev, sig, t, gain * rev, pan)
        if dly > 0:
            place(self.dly, sig, t, gain * dly, pan)

    # -- drums ----------------------------------------------------------------
    def kick(self, t, amp=1.0, kind="main", duck=True):
        if kind == "main":
            sig = self._k_main
        elif kind == "soft":
            sig = self._k_soft
        else:
            sig = self._k_big
        self.add("drums", sig, t, amp)
        if duck:
            self.kick_times.append((t, 1.0 if kind == "main" else 0.7))

    def prepare(self):
        rng = self.rng
        self._k_main = make_kick(rng)
        self._k_soft = make_soft_kick(rng)
        self._k_big = make_kick(rng, f_start=150.0, f_end=45.0, pitch_tau=0.036,
                                amp_tau=0.21, click=0.34, drive=1.35, dur=0.7)

    def clap(self, t, amp=0.4, pan=0.04, decay=0.07, rev=0.16, body=0.2, bright=1.0, pitch=1.0):
        sig = make_clap(self.pools, self.rng, amp=amp, decay=decay, body=body, pitch=pitch)
        self.add("drums", sig, t, 1.0, pan=pan, rev=rev)

    def closed_hat(self, t, amp=0.17, pan=0.12, decay=0.017):
        sig = make_closed_hat(self.pools, amp=amp, decay=decay)
        self.add("drums", sig, t, 1.0, pan=pan, rev=0.05)

    def open_hat(self, t, amp=0.23, pan=-0.06, decay=0.07):
        sig = make_open_hat(self.pools, amp=amp, decay=decay)
        self.add("drums", sig, t, 1.0, pan=pan, rev=0.08)

    def shaker(self, t, amp=0.08, pan=-0.25):
        sig = make_shaker(self.pools, amp=amp)
        self.add("drums", sig, t, 1.0, pan=pan, rev=0.04)

    def tamb(self, t, amp=0.09, pan=0.28):
        sig = make_tamb(self.pools, amp=amp)
        self.add("drums", sig, t, 1.0, pan=pan, rev=0.06)

    # -- bass -----------------------------------------------------------------
    def bass(self, t, midi, dur, amp=0.5, **kw):
        f = float(hz(midi))
        sig = make_sub_bass(f, dur, amp=amp, **kw)
        self.add("bass", sig, t, 1.0, pan=0.0)

    def sub_swell(self, t, freq, dur, amp=0.3, **kw):
        sig = make_sub_swell(freq, dur, amp=amp, **kw)
        self.add("bass", sig, t, 1.0, pan=0.0)

    # -- harmony --------------------------------------------------------------
    def pad(self, chord, t, dur, rms=0.11, attack=0.06, release=0.25, cutoff=1700.0,
            cutoff_end=None, rev=0.18, air=0.1, dly=0.0):
        sig = make_pad(self.rng, PADS[chord], dur, attack=attack, release=release,
                       cutoff=cutoff, cutoff_end=cutoff_end, air=air)
        self.add("harmony", sig, t, rms, rev=rev, dly=dly)

    # -- melody / plucks ------------------------------------------------------
    def pluck(self, t, midi, amp=0.2, dur=0.3, decay=0.11, bright=1.0, pan=0.0,
              rev=0.16, dly=0.22, stem="melody", fm_idx=1.5, body=0.22):
        sig = make_pluck(self.rng, self.pools, float(hz(midi)), dur=dur, decay=decay,
                         bright=bright, fm_idx=fm_idx, body=body)
        self.add(stem, sig, t, amp, pan=pan, rev=rev, dly=dly)

    def chime(self, t, midi, amp=0.25, dur=1.4, decay=0.45, bright=1.0, pan=0.0,
              rev=0.45, dly=0.28, stem="melody", inharm=1.0, shimmer=0.0):
        sig = make_chime(self.rng, float(hz(midi)), dur=dur, decay=decay, bright=bright,
                         inharm=inharm, shimmer=shimmer)
        self.add(stem, sig, t, amp, pan=pan, rev=rev, dly=dly)

    def sparkle(self, t, midi, amp=0.12, decay=0.24, pan=0.0, rev=0.6, dly=0.35, stem="fx"):
        sig = make_sparkle(self.rng, float(hz(midi)), decay=decay, bright=0.9, shimmer=0.25)
        self.add(stem, sig, t, amp, pan=pan, rev=rev, dly=dly)

    # -- FX / foley -----------------------------------------------------------
    def tick(self, t, freq, amp=0.12, decay=0.01, pan=0.0, rev=0.3, dly=0.0, stem="fx",
             click=0.5, partial=0.25):
        sig = make_tick_ping(self.rng, freq, amp=1.0, decay=decay, click=click, partial=partial)
        self.add(stem, sig, t, amp, pan=pan, rev=rev, dly=dly)

    def thump(self, t, amp=0.25, freq=72.0, decay=0.055, stem="fx", rev=0.1):
        sig = make_snap_thump(self.rng, amp=1.0, freq=freq, decay=decay)
        self.add(stem, sig, t, amp, rev=rev)

    def riser(self, t, dur, amp=0.25, f0=400.0, f1=5500.0, q=1.4, curve=2.0,
              pitch_from=None, pitch_to=None, pitch_amp=0.28, pitch_trem=(4.0, 12.0),
              revcym=0.0, stem="fx", rev=0.2):
        sig = make_riser(self.rng, dur, f0=f0, f1=f1, q=q, curve=curve,
                         pitch_from=pitch_from, pitch_to=pitch_to, pitch_amp=pitch_amp,
                         pitch_trem=pitch_trem, revcym=revcym)
        self.add(stem, sig, t, amp, rev=rev)

    def revcym(self, t, dur, amp=0.14, rev=0.35, stem="fx"):
        sig = make_revcym(self.rng, dur)
        self.add(stem, sig, t, amp, rev=rev)

    def whoosh(self, t, dur, amp=0.14, fc0=800.0, fc1=3200.0, peak_pos=0.45,
               pan_from=-0.35, pan_to=0.35, rev=0.25, stem="fx"):
        sig = make_whoosh(self.rng, dur, fc0=fc0, fc1=fc1, peak_pos=peak_pos,
                          pan_from=pan_from, pan_to=pan_to)
        self.add(stem, sig, t, amp, rev=rev)

    def impact(self, t, amp=0.6, pitch=55.0, boom=0.6, air=0.35, air_dur=1.5,
               air_decay=0.45, rev=0.35, stem="fx"):
        sig = make_impact(self.rng, self.pools, amp=amp, pitch=pitch, boom=boom, air=air,
                          air_dur=air_dur, air_decay=air_decay)
        self.add(stem, sig, t, 1.0, rev=rev)


# ----------------------------------------------------------------------------
# Section arrangers
# ----------------------------------------------------------------------------

def sec_hook(S: Song):
    """0.0-5.0 s (beats 0-10): logo snap 0.08, 'Open SQLite.' 0.5-1.5, lift at 2.5, riser 4.0-5.0."""
    # --- logo snap at 0.08 s: click + thump + glass A-E-B motif + reverb
    S.thump(0.08, amp=0.27, freq=70.0, decay=0.07, rev=0.25)
    S.tick(0.08, 2100.0, amp=0.19, decay=0.007, rev=0.35, click=0.9)
    S.tick(0.085, 3900.0, amp=0.08, decay=0.004, rev=0.3, click=0.6)
    for i, (m, a) in enumerate([(81, 0.19), (88, 0.15), (95, 0.10)]):
        S.chime(0.084 + 0.012 * i, m, amp=a, dur=1.6, decay=0.40, pan=(-0.2 + 0.2 * i),
                rev=0.55, dly=0.30, inharm=1.0, bright=0.9)

    # --- stage 1 "Open SQLite." (0.5-1.5): low sub swell, soft Am9 pad, clock ticks, shimmer
    S.sub_swell(0.10, float(hz(33)), 2.30, amp=0.27, attack=0.55, release=0.35,
                pulse_hz=2.0, pulse_depth=0.16)                      # A1, 0.10-2.40
    S.pad("Am9", 0.10, 2.35, rms=0.075, attack=0.55, release=0.28,
          cutoff=480.0, cutoff_end=1900.0, rev=0.28, air=0.12)
    for i, tk in enumerate([0.5, 1.0, 1.5, 2.0]):
        hi = (i % 2 == 0)
        S.tick(tk, 2093.0 if hi else 1568.0, amp=0.16 if hi else 0.12, decay=0.009,
               pan=0.18 if hi else -0.18, rev=0.35, click=0.4)
    S.thump(1.0, amp=0.16, freq=58.0, decay=0.085, rev=0.12)
    S.thump(2.0, amp=0.18, freq=58.0, decay=0.085, rev=0.12)

    shim = [(0.25, 76, 0.16, -0.35), (0.50, 83, 0.15, 0.35), (0.75, 88, 0.13, -0.25),
            (1.00, 84, 0.16, 0.30), (1.25, 83, 0.14, -0.30), (1.50, 88, 0.15, 0.30),
            (1.75, 81, 0.14, -0.25), (2.00, 84, 0.16, 0.30), (2.25, 88, 0.15, -0.30)]
    for t, m, a, p in shim:
        S.pluck(t, m, amp=a, dur=0.55, decay=0.22, bright=0.85, pan=p, rev=0.38, dly=0.38)

    # --- stage 2 "Nothing leaves this tab." (2.5-5.0): gentle lift / accent at 2.50
    S.kick(2.5, 0.34, kind="soft")
    S.thump(2.5, amp=0.20, freq=58.0, decay=0.08, rev=0.15)
    S.tick(2.5, 523.25, amp=0.15, decay=0.028, partial=0.2, click=0.4, pan=-0.08, rev=0.35, dly=0.22)
    for j, (m, a) in enumerate([(77, 0.14), (84, 0.16), (91, 0.11)]):   # F5 C6 G6 (Fmaj9 lift)
        S.chime(2.5 + 0.008 * j, m, amp=a, dur=1.8, decay=0.42, pan=(-0.25 + 0.25 * j),
                rev=0.50, dly=0.32, bright=0.95, shimmer=0.08)
    for tt, mm, aa, pp in ((2.95, 96, 0.060, -0.30), (3.35, 100, 0.055, 0.35),
                           (3.85, 91, 0.060, -0.25), (4.30, 98, 0.055, 0.30)):
        S.sparkle(tt, mm, amp=aa, decay=0.24, pan=pp, rev=0.60, dly=0.30)

    # pads + subs from 2.50: Fmaj9 (2.50-3.96), G6 (4.00-4.98) under the riser
    S.sub_swell(2.50, float(hz(29)), 1.42, amp=0.24, attack=0.30, release=0.25,
                pulse_hz=2.0, pulse_depth=0.16)                      # F1
    S.sub_swell(4.00, float(hz(31)), 0.96, amp=0.27, attack=0.22, release=0.10,
                pulse_hz=4.0, pulse_depth=0.20)                      # G1
    S.pad("Fmaj9", 2.50, 1.42, rms=0.082, attack=0.22, release=0.26,
          cutoff=1500.0, cutoff_end=2500.0, rev=0.26, air=0.16)
    S.pad("G6", 4.00, 0.94, rms=0.094, attack=0.18, release=0.12,
          cutoff=1900.0, cutoff_end=3100.0, rev=0.24, air=0.17)

    shim2 = [(2.75, 84, 0.15, -0.30), (3.00, 81, 0.15, 0.25), (3.25, 88, 0.16, -0.25),
             (3.50, 84, 0.16, 0.30), (3.75, 91, 0.16, -0.30), (3.875, 86, 0.15, 0.25)]
    for t, m, a, p in shim2:
        S.pluck(t, m, amp=a, dur=0.55, decay=0.22, bright=0.95, pan=p, rev=0.38, dly=0.38)
    # clock keeps ticking through the second stage (softer)
    for i, tk in enumerate([3.0, 3.5, 4.0, 4.5]):
        hi = (i % 2 == 0)
        S.tick(tk, 2093.0 if hi else 1568.0, amp=0.13 if hi else 0.10, decay=0.009,
               pan=0.18 if hi else -0.18, rev=0.35, click=0.4)

    # --- muted 16th pulse rising 3.25-5.0 (momentum into the drop)
    n_pulse = int(round((5.0 - 3.25) / 0.125))
    for i in range(n_pulse):
        t = 3.25 + i * 0.125
        frac = i / (n_pulse - 1)
        a = 0.085 + 0.15 * frac ** 1.3
        S.pluck(t, 55 if i % 2 == 0 else 62, amp=a, dur=0.14, decay=0.055,
                bright=0.45 + 0.25 * frac, pan=(-0.25 if i % 2 else 0.25), rev=0.08,
                dly=0.15, fm_idx=1.0, body=0.35)

    # --- riser 4.0-5.0 into the drop (A3 -> A4 glide + reverse cymbal + soft pickups)
    S.riser(4.0, 1.0, amp=0.29, f0=420.0, f1=6200.0, q=1.45, curve=2.1,
            pitch_from=float(hz(57)), pitch_to=float(hz(69)), pitch_amp=0.18,
            pitch_trem=(5.0, 14.0), rev=0.20)
    S.revcym(4.42, 0.58, amp=0.18, rev=0.3)
    for tt, a, pit in ((4.75, 0.14, 1.00), (4.875, 0.18, 1.05)):
        S.add("drums", make_snare(S.pools, amp=a, decay=0.05, pitch=pit), tt, 1.0, rev=0.18)


def sec_perf(S: Song):
    """5.0-11.0 s (beats 10-22): drop + four 1.5 s claims: 5.0 rows, 6.5 opens, 8.0 COUNT(*), 9.5 app size."""
    chords = [(5.0, "Am9"), (6.5, "Fmaj9"), (8.0, "Cadd9"), (9.5, "G6")]
    # drop impact / crash
    S.impact(5.0, amp=0.44, pitch=float(hz(33)), boom=0.55, air=0.34, air_dur=1.3,
             air_decay=0.32, rev=0.3)
    # kicks (4-on-floor) 5.0 .. 10.5
    for i in range(12):
        S.kick(5.0 + i * 0.5, 0.97 if i % 2 == 0 else 0.88, kind="main")
    # claps on the backbeat (every 1.0 s from 5.5)
    for tt in (5.5, 6.5, 7.5, 8.5, 9.5, 10.5):
        S.clap(tt, amp=0.43, decay=0.065, rev=0.18, body=0.22)
    # claim accents at 5.0, 6.5, 8.0, 9.5
    for t, ch in chords:
        first = (t == 5.0)
        S.chime(t, ARP[ch][2], amp=0.20 if first else 0.16, dur=0.6, decay=0.16,
                pan=-0.3, rev=0.3, dly=0.15, bright=0.9, inharm=1.4)
        S.chime(t + 0.006, ARP[ch][4], amp=0.14 if first else 0.11, dur=0.5, decay=0.12,
                pan=0.3, rev=0.3, dly=0.15, bright=0.9, inharm=1.4)
        S.tick(t, 1250.0, amp=0.24 if first else 0.20, decay=0.012, pan=0.12, rev=0.25,
               click=0.8, stem="fx")
        S.thump(t, amp=0.24 if first else 0.20, freq=float(hz(BASS[ch] + 12)),
                decay=0.06 if first else 0.05, rev=0.1)
    # hats / shakers: 16ths 5.0-11.0
    for b in range(12):
        tb = 5.0 + b * 0.5
        S.closed_hat(tb, amp=0.23, pan=0.14)
        S.closed_hat(tb + 0.125, amp=0.15, pan=0.2)
        S.open_hat(tb + 0.25, amp=0.25, pan=-0.08, decay=0.062)
        S.closed_hat(tb + 0.375, amp=0.17, pan=0.16)
        S.shaker(tb, amp=0.085, pan=-0.26)
        S.shaker(tb + 0.125, amp=0.065, pan=-0.3)
        S.shaker(tb + 0.25, amp=0.09, pan=-0.26)
        S.shaker(tb + 0.375, amp=0.065, pan=-0.3)
    # chords (1.5 s = 12 sixteenths each): bass, pad, arp
    bass_pat = ((0.0, 0, 0.21, 1.0), (0.25, 0, 0.105, 0.78), (0.5, 0, 0.16, 0.88),
                (0.75, 0, 0.11, 0.82), (1.0, 0, 0.16, 0.90), (1.25, 7, 0.10, 0.80),
                (1.375, 0, 0.105, 0.74))
    seq = [0, 1, 2, 3, 4, 3, 5, 4, 2, 3, 4, 3]
    vels = [1.0, 0.62, 0.78, 0.66, 0.92, 0.64, 0.80, 0.66, 0.72, 0.62, 0.78, 0.62]
    for t, ch in chords:
        root = BASS[ch]
        for off, deg, dur, vel in bass_pat:
            S.bass(t + off, root + deg, dur, amp=0.45 * vel, drive=1.9, mid_mix=0.52,
                   mid_cut=580.0, attack=0.005, release=0.05, decay=0.14, sustain=0.8)
        S.pad(ch, t, 1.45, rms=0.125, attack=0.05, release=0.24, cutoff=2200.0,
              cutoff_end=2500.0, rev=0.16, air=0.16)
        pool = ARP[ch]
        for k in range(12):
            tt = t + k * 0.125
            S.pluck(tt, pool[seq[k]], amp=0.30 * vels[k], dur=0.26, decay=0.10,
                    bright=1.06, pan=(0.33 if k % 2 else -0.33), rev=0.17, dly=0.24)
            if k > 0:   # octave-up glass doubling keeps the arp present on small speakers
                S.pluck(tt, pool[seq[k]] + 12, amp=0.40 * 0.30 * vels[k], dur=0.20, decay=0.075,
                        bright=1.10, pan=(-0.30 if k % 2 else 0.30), rev=0.20, dly=0.24)
    # short riser 10.5-11.0 into the workflow section
    S.riser(10.5, 0.5, amp=0.22, f0=650.0, f1=5600.0, q=1.5, curve=2.2, rev=0.2)
    S.revcym(10.62, 0.38, amp=0.14, rev=0.3)


def sec_workflow(S: Song):
    """11.0-19.0 s (beats 22-38): four 2 s cards; card ticks at 11/13/15/17, mid-card lifts at 12/14/16/18."""
    cards = [(11.0, "Fmaj9"), (13.0, "Cadd9"), (15.0, "G6"), (17.0, "Am7")]
    glass = [1174.66, 1318.51, 1567.98, 1760.00]   # D6 E6 G6 A6
    wood = [523.25, 587.33, 659.25, 783.99]        # C5  D5 E5 G5
    # mid-card breath: (chime pair, quick 16th run)
    mids = [([81, 84], [72, 81, 84]),    # 12.0 Fmaj9: A5 + C6, run C5 A5 C6
            ([79, 86], [74, 79, 86]),    # 14.0 Cadd9: G5 + D6, run D5 G5 D6
            ([83, 86], [71, 83, 86]),    # 16.0 G6:    B5 + D6, run B4 B5 D6
            ([84, 88], [76, 84, 88])]    # 18.0 Am7:   C6 + E6, run E5 C6 E6

    for ci, (t0, ch) in enumerate(cards):
        # ================= main card tick at t0 (identifies the card) =================
        lvl = 1.0 + 0.06 * ci
        S.tick(t0, 3200.0, amp=0.26 * lvl, decay=0.004, click=1.0, rev=0.30, dly=0.20)
        S.tick(t0, wood[ci], amp=0.27 * lvl, decay=0.028, partial=0.2, click=0.35, pan=-0.12,
               rev=0.25, dly=0.18)
        S.chime(t0, midi_from_hz(glass[ci]), amp=0.26 * lvl, dur=1.1, decay=0.20, pan=0.18,
                rev=0.45, dly=0.30, bright=1.12, inharm=1.0)
        S.thump(t0, amp=0.19 * lvl, freq=float(hz(BASS[ch]) * 2.0), decay=0.045, rev=0.12)
        # ================= mid-card breath at t0 + 1.0 (smaller than the card tick) =========
        tm = t0 + 1.0
        cm, run = mids[ci]
        S.chime(tm, cm[0], amp=0.135, dur=1.4, decay=0.34, pan=-0.22, rev=0.48, dly=0.32, bright=1.05)
        S.chime(tm + 0.010, cm[1], amp=0.120, dur=1.4, decay=0.32, pan=0.22, rev=0.48, dly=0.32, bright=1.08)
        for j, (mm, aa) in enumerate(zip(run, (0.10, 0.105, 0.12))):
            S.pluck(tm + j * 0.0625, mm, amp=aa, dur=0.30, decay=0.13, bright=0.95,
                    pan=(-0.3, 0.0, 0.3)[j], rev=0.28, dly=0.36)
        S.open_hat(tm, amp=0.10, pan=0.06, decay=0.05)
        S.tamb(tm, amp=0.055, pan=-0.2)
        # ================= 2 s groove (two 1 s bars) =================
        pool = ARP[ch]
        seq = [0, 2, 1, 3, 2, 4, 5, 3]
        vels = [0.85, 0.60, 0.72, 0.60, 0.78, 0.60, 0.75, 0.60]
        for h in range(2):
            t = t0 + h * 1.0
            S.kick(t, 0.88, kind="main")
            S.kick(t + 0.75, 0.72, kind="main")
            S.clap(t + 0.5, amp=0.33, decay=0.06, rev=0.16, body=0.16)
            hvs = [0.42, 0.24, 0.0, 0.28, 0.38, 0.23, 0.0, 0.30]
            for k in range(8):
                tt = t + k * 0.125
                if k == 2:
                    S.open_hat(tt, amp=0.24, pan=-0.10, decay=0.06)
                elif k == 6:
                    S.open_hat(tt, amp=0.20, pan=0.12, decay=0.055)
                else:
                    S.closed_hat(tt, amp=0.21 * hvs[k] / 0.42, pan=(0.16 if k % 2 else -0.16))
                S.shaker(tt, amp=(0.090 if k in (0, 4) else 0.066), pan=(-0.28 if k % 2 else 0.28))
            for k in range(4):
                S.tamb(t + k * 0.25, amp=0.085, pan=0.30)
            # bouncy pluck bass
            root = BASS[ch]
            for off, deg, dur, vel in ((0.0, 0, 0.15, 1.0), (0.25, 0, 0.085, 0.72),
                                       (0.5, 0, 0.125, 0.86), (0.75, 12, 0.095, 0.80)):
                S.bass(t + off, root + deg, dur, amp=0.43 * vel, drive=1.7, mid_mix=0.52,
                       mid_cut=640.0, attack=0.005, release=0.045, decay=0.07, sustain=0.5)
            # bright pad
            S.pad(ch, t, 0.95, rms=0.106, attack=0.04, release=0.20, cutoff=2950.0,
                  cutoff_end=3200.0, rev=0.18, air=0.18)
            # clean bright 16th plucks + syncopated lead plucks
            for k in range(8):
                S.pluck(t + k * 0.125, pool[seq[k]], amp=0.22 * vels[k], dur=0.20, decay=0.075,
                        bright=1.15, pan=(-0.4 if k % 2 else 0.4), rev=0.17, dly=0.28)
            for off, idx, vel, pan in ((0.25, 4, 0.95, 0.25), (0.625, 5, 0.85, -0.25),
                                       (0.875, 3, 0.82, 0.30)):
                S.pluck(t + off, pool[idx], amp=0.27 * vel, dur=0.36, decay=0.17, bright=1.02,
                        pan=pan, rev=0.26, dly=0.34, stem="melody")
    # riser 18.5-19.0 into the privacy strip
    S.riser(18.5, 0.5, amp=0.20, f0=700.0, f1=4200.0, q=1.5, curve=2.2, rev=0.22)
    S.revcym(18.64, 0.36, amp=0.12, rev=0.3)


def sec_privacy(S: Song):
    """19.0-26.0 s (beats 38-52): stripped section; accents 19/20/21 (1 s apart), CSP 22, offline 24, riser 25-26."""
    blocks = [(19.0, 1.0, "Am9"), (20.0, 1.0, "Fmaj9"), (21.0, 1.0, "Dm9"),
              (22.0, 2.0, "Esus4"), (24.0, 2.0, "Fmaj9")]
    S.whoosh(18.98, 0.36, amp=0.13, fc0=2800.0, fc1=600.0, peak_pos=0.45,
             pan_from=0.3, pan_to=-0.3)

    # --- sustained sub + dark pad per block (pad slowly opens)
    for i, (t, dur, ch) in enumerate(blocks):
        root = BASS[ch]
        S.bass(t, root, dur - 0.04, amp=0.245 + 0.012 * i, drive=1.45, mid_mix=0.32,
               mid_cut=440.0, attack=0.035, release=0.16, decay=None, sustain=1.0)
        S.pad(ch, t, dur - 0.03, rms=0.074 + 0.006 * i, attack=0.12, release=0.30,
              cutoff=850.0 + 70.0 * i, cutoff_end=1000.0 + 90.0 * i, rev=0.32, air=0.10)

    # --- sparse heartbeat pulse (soft kicks)
    pulse_times = [(19.0, 0.27), (19.5, 0.17), (20.0, 0.27), (20.5, 0.17),
                   (21.0, 0.28), (21.5, 0.17), (22.0, 0.29), (22.5, 0.18),
                   (23.0, 0.21), (23.5, 0.18), (24.0, 0.29), (24.5, 0.20),
                   (25.0, 0.30), (25.25, 0.25), (25.5, 0.32), (25.75, 0.36)]
    for tt, a in pulse_times:
        S.kick(tt, a, kind="soft")

    # --- ticking pulse: 8ths 19.0-25.0, 16ths 25.0-26.0; level and pitch creep up (E6 -> B6)
    tick_times = [19.0 + 0.25 * i for i in range(24)] + [25.0 + 0.125 * i for i in range(8)]
    for i, tt in enumerate(tick_times):
        if tt >= 26.0 - 1e-9:
            continue
        frac = (tt - 19.0) / 7.0
        freq = 1318.51 * (1.0 + 0.4983 * frac) * (1.0 if i % 2 == 0 else 1.5)
        S.tick(tt, freq, amp=0.07 + 0.07 * frac, decay=0.007, pan=(0.28 if i % 2 else -0.28),
               rev=0.26, dly=0.18, click=0.35)

    # --- filtered arp: 8ths 19.0-24.0, 16ths 24.0-26.0; brightness/amp open slowly
    seq = [0, 2, 1, 3, 2, 4, 3, 2]
    for ci, (t0, dur, ch) in enumerate(blocks):
        pool = ARP_LOW[ch]
        step = 0.0625 if t0 >= 24.0 else 0.125
        nsteps = int(round(dur / step))
        for k in range(nsteps):
            tt = t0 + k * step
            if tt >= 25.9:
                continue
            frac = (tt - 19.0) / 7.0
            bright = 0.28 + 0.80 * min(1.0, frac / 0.9) ** 1.35
            amp = (0.105 + 0.095 * frac ** 1.25) * (1.0 if k % 4 == 0 else 0.78)
            idx = seq[(k + ci * 2) % len(seq)]
            S.pluck(tt, pool[idx], amp=amp, dur=0.24 if step > 0.1 else 0.14,
                    decay=0.10 if step > 0.1 else 0.065, bright=bright, fm_idx=1.5,
                    pan=(0.35 if (k + ci) % 2 else -0.35), rev=0.22, dly=0.30)

    # --- statement accents (clear and dry: crisp click + wood + glass + thump, short reverb)
    accents = [
        # (t, glass midi(s), wood hz, thump hz, level, lock, double_lock)
        (19.0, [81], 440.00, 110.00, 0.97, False, False),        # "No backend."   A5 (Am9)
        (20.0, [84], 523.25, 87.31, 0.96, False, False),         # "No account."   C6 (Fmaj9)
        (21.0, [86], 440.00, 73.42, 1.00, False, False),         # "No analytics." D6 (Dm9)
        (22.0, [88, 83], 493.88, 82.41, 1.16, True, True),       # CSP reveal: E6+B5 (E7sus4) + double lock
        (24.0, [77, 84, 88], 440.00, 87.31, 1.10, True, False),  # "Works offline." F5+C6+E6 (Fmaj9) + lock
    ]
    for tt, gm, whz, lowhz, lvl, lock, double_lock in accents:
        S.thump(tt, amp=0.27 * lvl, freq=lowhz, decay=0.06, rev=0.10)
        S.tick(tt, whz, amp=0.24 * lvl, decay=0.022, partial=0.25, click=0.75, pan=-0.08,
               rev=0.20, dly=0.10)
        S.tick(tt, 3100.0, amp=0.23 * lvl, decay=0.0035, click=1.0, rev=0.16)
        for j, m in enumerate(gm):
            S.chime(tt + 0.004 * j, m, amp=0.20 * lvl, dur=1.2, decay=0.26, bright=0.95,
                    pan=(-0.22 if j == 0 else 0.22), rev=0.30, dly=0.22)
        if lock:
            S.tick(tt + 0.065, 2600.0, amp=0.13 * lvl, decay=0.004, click=0.85, pan=0.10, rev=0.14)
            S.tick(tt + 0.105, 2100.0, amp=0.10 * lvl, decay=0.004, click=0.85, pan=-0.10, rev=0.14)
        if double_lock:
            S.tick(tt + 0.165, 2400.0, amp=0.11 * lvl, decay=0.004, click=0.85, pan=0.12, rev=0.14)
            S.tick(tt + 0.205, 1950.0, amp=0.085 * lvl, decay=0.004, click=0.85, pan=-0.12, rev=0.14)

    # --- rising tension 25.0-26.0: air riser + fifth glide F4 -> C5 + reverse cymbal
    S.riser(25.0, 1.0, amp=0.27, f0=520.0, f1=5600.0, q=1.5, curve=2.0,
            pitch_from=float(hz(65)), pitch_to=float(hz(72)), pitch_amp=0.19,
            pitch_trem=(6.0, 16.0), rev=0.25)
    S.revcym(25.42, 0.58, amp=0.19, rev=0.3)


def sec_theme(S: Song):
    """26.0-34.0 s (beats 52-68): warm release 26.0, 'Still here.' lift 26.9, theme cuts 29/30/31/32.5, lift into 34."""
    blocks = [(26.0, 1.0, "Fmaj9"), (27.0, 1.0, "Cadd9"), (28.0, 1.0, "G6"),
              (29.0, 1.0, "Am7"), (30.0, 1.0, "Cadd9"), (31.0, 1.5, "G6"),
              (32.5, 1.5, "Fmaj9")]
    S.whoosh(26.0, 0.42, amp=0.12, fc0=3400.0, fc1=750.0, peak_pos=0.35,
             pan_from=-0.3, pan_to=0.3)

    # ---- chimes ------------------------------------------------------------
    for i, m in enumerate([77, 81, 84, 88, 91]):     # 26.0 "Refresh." Fmaj9 cluster F5 A5 C6 E6 G6
        S.chime(26.0 + 0.010 * i, m, amp=0.142 - 0.011 * i, dur=2.2, decay=0.55,
                pan=(-0.35 + 0.17 * i), rev=0.44, dly=0.26, bright=1.12, shimmer=0.12)
    # 26.9 "Still here." lift: chime triple + soft thump + quick upward glass flick
    S.thump(26.9, amp=0.10, freq=87.31, decay=0.055, rev=0.12)
    S.tick(26.9, 523.25, amp=0.095, decay=0.024, partial=0.2, click=0.4, pan=-0.06, rev=0.3, dly=0.2)
    for j, (m, a) in enumerate([(81, 0.128), (84, 0.119), (88, 0.104)]):   # A5 C6 E6
        S.chime(26.9 + 0.008 * j, m, amp=a, dur=1.7, decay=0.45, pan=(-0.24 + 0.24 * j),
                rev=0.48, dly=0.32, bright=1.10, shimmer=0.06)
    for j, (m, a) in enumerate([(72, 0.100), (76, 0.110), (81, 0.122)]):   # C5 E5 A5 quick flick
        S.pluck(26.9 + j * 0.0625, m, amp=a, dur=0.30, decay=0.13, bright=0.98,
                pan=(-0.3, 0.0, 0.3)[j], rev=0.28, dly=0.34)
    # 27.0 Cadd9 soft cluster; 28.0 G6 soft cluster
    for i, (m, a) in enumerate([(79, 0.105), (84, 0.097), (86, 0.083)]):
        S.chime(27.0 + 0.010 * i, m, amp=a, dur=1.7, decay=0.44, pan=(-0.28 + 0.2 * i),
                rev=0.44, dly=0.26, bright=1.10)
    for i, (m, a) in enumerate([(83, 0.12), (86, 0.109), (91, 0.092), (88, 0.083)]):
        S.chime(28.0 + 0.010 * i, m, amp=a, dur=1.7, decay=0.45, pan=(-0.3 + 0.2 * i),
                rev=0.44, dly=0.26, bright=1.10)
    # 29.0 "Dark." -> Am7; 30.0 "Light." -> Cadd9; 31.0 "Auto." -> G6; 32.5 "Desktop. Mobile." -> Fmaj9
    theme_cuts = [
        (29.0, [(81, 0.138), (84, 0.129), (88, 0.115), (91, 0.101)], 440.00, 110.00, 0.15, -0.05),
        (30.0, [(84, 0.147), (86, 0.124), (88, 0.138), (91, 0.110)], 523.25, 130.81, 0.18, -0.02),
        (31.0, [(83, 0.138), (86, 0.129), (91, 0.115), (88, 0.101)], 659.25, 98.00, 0.16, -0.04),
        (32.5, [(77, 0.133), (81, 0.129), (84, 0.120), (88, 0.110), (91, 0.092)], 523.25, 87.31, 0.19, -0.02),
    ]
    for tt, notes, whz, lowhz, lvl, pn in theme_cuts:
        S.thump(tt, amp=lvl, freq=lowhz, decay=0.055, rev=0.12)
        S.tick(tt, whz, amp=lvl * 1.05, decay=0.026, partial=0.2, click=0.45, pan=pn, rev=0.28, dly=0.20)
        S.tick(tt, 3200.0, amp=lvl * 0.85, decay=0.0035, click=0.9, rev=0.24)
        for j, (m, a) in enumerate(notes):
            S.chime(tt + 0.008 * j, m, amp=a, dur=2.0, decay=0.48, pan=(-0.32 + 0.16 * j),
                    rev=0.44, dly=0.26, bright=1.12, shimmer=0.08)
    # 32.5 lift run: C6 E6 G6 A6 in 16ths (after the chime cluster)
    for j, (m, a) in enumerate([(84, 0.080), (88, 0.088), (91, 0.097), (93, 0.106)]):
        S.chime(32.5 + 0.125 * j, m, amp=a, dur=0.9, decay=0.26, pan=(-0.25 + 0.17 * j),
                rev=0.46, dly=0.30, bright=1.14)

    # ---- light optimistic groove: drums 26.0-34.0 (8 x 1 s) ----------------
    for u in range(8):
        t = 26.0 + u * 1.0
        S.kick(t, 0.73, kind="main")
        S.kick(t + 0.5, 0.59, kind="main")
        S.clap(t + 0.5, amp=0.26, decay=0.06, rev=0.18, body=0.16)
        hvs = [0.40, 0.22, 0.0, 0.26, 0.36, 0.22, 0.0, 0.28]
        for k in range(8):
            tt = t + k * 0.125
            if k == 2:
                S.open_hat(tt, amp=0.20, pan=-0.10, decay=0.065)
            elif k == 6:
                S.open_hat(tt, amp=0.18, pan=0.12, decay=0.06)
            else:
                S.closed_hat(tt, amp=0.19 * hvs[k] / 0.40, pan=(0.15 if k % 2 else -0.15))
            S.shaker(tt, amp=(0.09 if k in (0, 4) else 0.068), pan=(-0.26 if k % 2 else 0.26))
        for k in range(4):
            S.tamb(t + k * 0.25, amp=0.075, pan=0.28)

    # ---- warm pads, bass, arps per harmonic block ---------------------------
    seq = [0, 2, 1, 3, 2, 4, 5, 4]
    vels = [0.80, 0.58, 0.70, 0.58, 0.76, 0.58, 0.72, 0.58]
    for bi, (t0, dur, ch) in enumerate(blocks):
        lift = (t0 >= 32.5)
        S.pad(ch, t0, dur - 0.06, rms=0.104 if lift else 0.098, attack=0.05, release=0.26,
              cutoff=2400.0 if lift else 2200.0, cutoff_end=2850.0 if lift else 2500.0,
              rev=0.20, air=0.17 if lift else 0.16, dly=0.05)
        # warm bass: root (long) on each second, octave on x.5, fifth on x.75
        root = BASS[ch]
        nfull = int(dur)
        for s in range(nfull):
            tb = t0 + s
            for off, deg, d, vel in ((0.0, 0, 0.40, 1.0), (0.5, 12, 0.19, 0.76), (0.75, 7, 0.19, 0.82)):
                if off >= dur - s:
                    continue
                S.bass(tb + off, root + deg, d, amp=0.39 * vel, drive=1.65, mid_mix=0.48,
                       mid_cut=540.0, attack=0.008, release=0.07, decay=0.16, sustain=0.8)
        if dur - nfull >= 0.49:
            tb = t0 + nfull
            for off, deg, d, vel in ((0.0, 0, 0.40, 0.96), (0.25, 7, 0.18, 0.78)):
                S.bass(tb + off, root + deg, d, amp=0.39 * vel, drive=1.65, mid_mix=0.48,
                       mid_cut=540.0, attack=0.008, release=0.07, decay=0.16, sustain=0.8)
        # glassy 16th arpeggio
        pool = ARP[ch]
        n16 = int(round(dur / 0.125))
        for k in range(n16):
            tt = t0 + k * 0.125
            S.pluck(tt, pool[seq[k % 8]], amp=(0.156 if lift else 0.148) * vels[k % 8],
                    dur=0.32, decay=0.125, bright=1.02 if lift else 0.97,
                    pan=(-0.4 if k % 2 else 0.4), rev=0.24, dly=0.32)

    # gentle top-line answer 27.25-28.75
    for tt, m, a, p in ((27.25, 74, 0.135, -0.2), (27.5, 79, 0.145, 0.2), (27.75, 83, 0.15, -0.1),
                        (28.0, 84, 0.16, 0.2), (28.25, 88, 0.145, -0.25), (28.5, 86, 0.125, 0.2),
                        (28.75, 83, 0.135, -0.15)):
        S.pluck(tt, m, amp=a * 0.95, dur=0.5, decay=0.26, bright=0.9, pan=p, rev=0.34, dly=0.34)

    # ---- subtle lift into 34.0 (riser 33.5-34.0 + reverse cymbal + soft snare pickups) ------
    S.riser(33.5, 0.5, amp=0.21, f0=650.0, f1=5000.0, q=1.5, curve=2.2, rev=0.22)
    S.revcym(33.68, 0.32, amp=0.14, rev=0.3)
    for tt, a, pit in ((33.75, 0.14, 1.00), (33.875, 0.18, 1.05)):
        S.add("drums", make_snare(S.pools, amp=a, decay=0.05, pitch=pit), tt, 1.0, rev=0.18)


def sec_build(S: Song):
    """34.0-40.0 s (beats 68-80): 'Written in Blood' build; cuts 36.0 / 37.5; node ticks 37.7/38.0/38.3; roll+riser 39-40."""
    S.whoosh(33.97, 0.34, amp=0.13, fc0=700.0, fc1=3000.0, peak_pos=0.5)
    # ---- entry at 34.0: impact + chime cluster + pad
    S.impact(34.0, amp=0.36, pitch=float(hz(33)), boom=0.58, air=0.40, air_dur=1.5,
             air_decay=0.40, rev=0.30)
    for i, (m, a) in enumerate([(81, 0.17), (84, 0.15), (88, 0.13), (91, 0.11)]):   # A5 C6 E6 G6 (Am7)
        S.chime(34.0 + 0.010 * i, m, amp=a, dur=1.8, decay=0.48, pan=(-0.3 + 0.2 * i),
                rev=0.5, dly=0.30, shimmer=0.08)

    # ---- pads (Am7 -> Fmaj9 -> G6 -> G6 lift)
    S.pad("Am7", 34.0, 1.97, rms=0.122, attack=0.04, release=0.24, cutoff=2050.0,
          cutoff_end=2300.0, rev=0.16, air=0.13)
    S.pad("Fmaj9", 36.0, 1.47, rms=0.136, attack=0.05, release=0.22, cutoff=2250.0,
          cutoff_end=2600.0, rev=0.16, air=0.14)
    S.pad("G6", 37.5, 1.47, rms=0.148, attack=0.05, release=0.22, cutoff=2500.0,
          cutoff_end=2850.0, rev=0.16, air=0.14)
    S.pad("G6", 39.0, 0.95, rms=0.146, attack=0.04, release=0.10, cutoff=2900.0,
          cutoff_end=3500.0, rev=0.16, air=0.16)

    # ---- kicks: 4-on-floor 34.0-39.0, then 39.0/39.25/39.5/39.75
    for i in range(10):
        S.kick(34.0 + i * 0.5, 0.95 if i % 2 == 0 else 0.88, kind="main")
    for tt, a in ((39.0, 0.95), (39.25, 0.90), (39.5, 0.92), (39.75, 0.94)):
        S.kick(tt, a, kind="main")
    for tt in (34.5, 35.5, 36.5, 37.5, 38.5):
        S.clap(tt, amp=0.38, decay=0.06, rev=0.18)

    # ---- hats / shakers: 16ths 34.0-39.5, 32nds 39.5-40.0
    t = 34.0
    while t < 39.5 - 1e-9:
        step = int(round((t - 34.0) / 0.125))
        frac = min(1.0, (t - 34.0) / 5.5)
        if step % 4 == 2:
            S.open_hat(t, amp=0.20 + 0.035 * frac, pan=-0.08, decay=0.06)
        elif step % 4 != 0:
            S.closed_hat(t, amp=(0.11 + 0.04 * frac) * (1.15 if step % 2 else 1.0), pan=0.15)
        else:
            S.closed_hat(t, amp=0.17 + 0.03 * frac, pan=-0.14)
        S.shaker(t, amp=0.06 + 0.03 * frac, pan=(-0.26 if step % 2 else 0.26))
        t += 0.125
    while t < 40.0 - 1e-9:
        step = int(round((t - 39.5) / 0.0625))
        if step % 2 == 0:
            S.closed_hat(t, amp=0.15 + 0.02 * step, pan=0.15)
        else:
            S.closed_hat(t, amp=0.10 + 0.015 * step, pan=-0.15)
        S.shaker(t, amp=0.055 + 0.008 * step, pan=0.1)
        t += 0.0625

    # ---- bass: Am7 34-36 (perf-style x2), Fmaj9 36-37.5, G6 37.5-38.5 dense, 38.5-40 16th pulse
    perf_pat = ((0.0, 0, 0.21, 1.0), (0.25, 0, 0.105, 0.78), (0.5, 0, 0.16, 0.88),
                (0.75, 7, 0.10, 0.80), (0.875, 0, 0.105, 0.74))
    for tt in (34.0, 35.0):
        for off, deg, dur, vel in perf_pat:
            S.bass(tt + off, BASS["Am7"] + deg, dur, amp=0.46 * vel, drive=1.9, mid_mix=0.52,
                   mid_cut=580.0, attack=0.005, release=0.05, decay=0.14, sustain=0.8)
    dense_pat = ((0.0, 0, 0.17, 1.0), (0.25, 0, 0.10, 0.80), (0.375, 0, 0.08, 0.70),
                 (0.5, 0, 0.11, 0.87), (0.625, 12, 0.08, 0.72), (0.75, 0, 0.10, 0.83),
                 (0.875, 0, 0.08, 0.77))
    for tt, ch in ((36.0, "Fmaj9"), (37.5, "G6")):
        for off, deg, dur, vel in dense_pat:
            S.bass(tt + off, BASS[ch] + deg, dur, amp=0.46 * vel, drive=1.9, mid_mix=0.52,
                   mid_cut=580.0, attack=0.005, release=0.05, decay=0.12, sustain=0.8)
    for off, dur, vel in ((0.0, 0.15, 0.95), (0.25, 0.10, 0.82), (0.375, 0.08, 0.86)):   # 37.0-37.5 F
        S.bass(37.0 + off, BASS["Fmaj9"], dur, amp=0.46 * vel, drive=1.9, mid_mix=0.52,
               mid_cut=580.0, attack=0.005, release=0.05, decay=0.12, sustain=0.8)
    root_g = BASS["G6"]
    degs = [0, 0, 12, 0, 0, 12, 0, 0, 12, 0, 12, 12]
    vels = [0.88, 0.72, 0.80, 0.74, 0.90, 0.76, 0.86, 0.80, 0.92, 0.86, 0.94, 0.96]
    for k in range(12):
        S.bass(38.5 + k * 0.125, root_g + degs[k], 0.105, amp=0.47 * vels[k], drive=1.95,
               mid_mix=0.54, mid_cut=620.0, attack=0.005, release=0.045, decay=0.10, sustain=0.82)
    S.sub_swell(39.0, float(hz(31)), 0.985, amp=0.15, attack=0.6, release=0.02,
                pulse_hz=8.0, pulse_depth=0.12)

    # ---- arps: 16ths 34.0-39.5 (brightening, octave doubled), 32nds 39.5-40.0
    arp_blocks = [
        (34.0, 1.0, "Am7", [0, 1, 2, 3, 4, 3, 2, 1], 0.260, 1.04, 0.100),
        (35.0, 1.0, "Am7", [0, 2, 1, 3, 4, 3, 2, 1], 0.265, 1.07, 0.100),
        (36.0, 1.0, "Fmaj9", [0, 2, 1, 3, 2, 5, 4, 3], 0.282, 1.10, 0.095),
        (37.0, 0.5, "Fmaj9", [0, 2, 1, 3], 0.282, 1.12, 0.090),
        (37.5, 1.0, "G6", [0, 2, 1, 3, 2, 4, 5, 4], 0.282, 1.16, 0.085),
        (38.5, 1.0, "G6", [5, 4, 3, 4, 5, 3, 4, 2], 0.285, 1.20, 0.080),
    ]
    for start, dur, ch, seq, amp, bright, decay in arp_blocks:
        pool = ARP[ch]
        for k in range(len(seq)):
            tt = start + k * 0.125
            frac = min(1.0, max(0.0, (tt - 34.0) / 5.5))
            a = amp * (0.74 + 0.26 * frac) * (1.0 if k % 4 == 0 else 0.84)
            S.pluck(tt, pool[seq[k]], amp=a, dur=0.24, decay=decay, bright=bright,
                    pan=(0.34 if k % 2 else -0.34), rev=0.16, dly=0.20)
            if k > 0:
                S.pluck(tt, pool[seq[k]] + 12, amp=0.38 * a, dur=0.20, decay=0.07,
                        bright=min(1.25, bright + 0.05), pan=(-0.32 if k % 2 else 0.32),
                        rev=0.18, dly=0.20)
    pool = ARP["G6"]
    seq32 = [0, 2, 3, 4, 5, 4, 3, 2]
    for k in range(16):
        tt = 39.5 + k * 0.0625
        frac = k / 15.0
        S.pluck(tt, pool[seq32[k % 8]], amp=0.160 + 0.092 * frac, dur=0.13, decay=0.055,
                bright=1.15 + 0.15 * frac, pan=(0.4 if k % 2 else -0.4), rev=0.15, dly=0.16)

    # ---- 36.0 "Read-only by design." soft accent / chord change (Fmaj9)
    S.thump(36.0, amp=0.17, freq=87.31, decay=0.055, rev=0.10)
    S.tick(36.0, 440.0, amp=0.17, decay=0.022, partial=0.25, click=0.6, pan=-0.08, rev=0.26, dly=0.14)
    S.tick(36.0, 3100.0, amp=0.14, decay=0.0035, click=0.9, rev=0.20)
    for j, (m, a) in enumerate([(81, 0.16), (84, 0.135)]):    # A5 + C6
        S.chime(36.0 + 0.004 * j, m, amp=a, dur=1.2, decay=0.28, pan=(-0.2 if j == 0 else 0.2),
                rev=0.42, dly=0.26)
    # ---- 37.5 "Engine + SQL validation in Blood." accent / chord change (G6)
    S.thump(37.5, amp=0.20, freq=98.00, decay=0.06, rev=0.10)
    S.tick(37.5, 493.88, amp=0.21, decay=0.024, partial=0.25, click=0.7, pan=-0.08, rev=0.28, dly=0.16)
    S.tick(37.5, 3100.0, amp=0.18, decay=0.0035, click=0.9, rev=0.20)
    for j, (m, a) in enumerate([(83, 0.19), (86, 0.16)]):     # B5 + D6
        S.chime(37.5 + 0.004 * j, m, amp=a, dur=1.3, decay=0.30, pan=(-0.2 if j == 0 else 0.2),
                rev=0.42, dly=0.26)
    # ---- pipeline node ticks 37.7 / 38.0 / 38.3 (D, G, B clean ascending UI pings)
    nodes = [(37.7, 587.33, 86, 0.18), (38.0, 783.99, 91, 0.185), (38.3, 987.77, 95, 0.19)]
    for tt, whz, gm, a in nodes:
        S.tick(tt, 3400.0, amp=a * 1.2, decay=0.0035, click=1.0, pan=0.05, rev=0.20, dly=0.14)
        S.tick(tt, whz, amp=a * 1.25, decay=0.026, partial=0.2, click=0.4, pan=-0.12, rev=0.22, dly=0.16)
        S.chime(tt, gm, amp=a * 1.05, dur=0.7, decay=0.14, bright=1.0, pan=0.16, rev=0.32, dly=0.24)

    # ---- accelerating snare / clap roll 39.0-40.0 + strong riser + reverse cymbal
    hits = [(39.0, 0.30, 1.00), (39.25, 0.34, 1.02), (39.5, 0.39, 1.04),
            (39.625, 0.43, 1.06), (39.75, 0.46, 1.08), (39.8125, 0.49, 1.10),
            (39.875, 0.53, 1.13), (39.9375, 0.58, 1.16)]
    for tt, a, pit in hits:
        dec = 0.05 - 0.012 * (pit - 1.0) / 0.16
        S.add("drums", make_snare(S.pools, amp=a, decay=dec, pitch=pit), tt, 1.0, rev=0.2)
        S.clap(tt, amp=a * 0.45, decay=0.035, rev=0.15, body=0.10, pitch=pit)
    S.riser(39.0, 1.0, amp=0.36, f0=280.0, f1=6800.0, q=1.45, curve=2.0,
            pitch_from=float(hz(55)), pitch_to=float(hz(74)), pitch_amp=0.25,
            pitch_trem=(6.0, 16.0), rev=0.22)
    S.revcym(39.2, 0.8, amp=0.20, rev=0.3)


def sec_finale(S: Song):
    """40.0-44.0 s (beats 80-88): resolved landing 40.0; copy beats 40.5/41.0/41.5/42.0-42.16/42.5; final 43.0; fade."""
    rng = S.rng
    # ---- big resolved impact at 40.0 (Cadd9)
    S.impact(40.0, amp=0.31, pitch=float(hz(36)), boom=0.60, air=0.46, air_dur=2.1,
             air_decay=0.55, rev=0.26)
    S.kick(40.0, 0.76, kind="big")
    S.bass(40.0, 36, 0.86, amp=0.40, drive=2.0, mid_mix=0.56, mid_cut=600.0,
           attack=0.008, release=0.22, decay=0.30, sustain=0.78)
    S.pad("Cadd9", 40.0, 1.98, rms=0.126, attack=0.03, release=0.36, cutoff=2500.0,
          cutoff_end=3000.0, rev=0.24, air=0.17, dly=0.04)
    # wordmark chime cluster: C6 D6 E6 G6 C7
    for i, (m, a) in enumerate([(84, 0.195), (86, 0.138), (88, 0.176), (91, 0.164), (96, 0.110)]):
        S.chime(40.0 + 0.010 * i, m, amp=a, dur=2.6, decay=0.62, pan=(-0.36 + 0.18 * i),
                rev=0.50, dly=0.32, bright=1.10, shimmer=0.15)

    # ---- lifted groove 40.0-42.0
    for tt, a in ((40.5, 0.78), (41.0, 0.82), (41.5, 0.74)):
        S.kick(tt, a, kind="main")
    for tt, a in ((40.5, 0.34), (41.5, 0.32)):
        S.clap(tt, amp=a, decay=0.065, rev=0.20, body=0.18)
    t = 40.0
    while t < 42.0 - 1e-9:
        step = int(round((t - 40.0) / 0.125))
        s8 = step % 8
        if s8 == 2:
            S.open_hat(t, amp=0.21, pan=-0.10, decay=0.062)
        elif s8 == 6:
            S.open_hat(t, amp=0.18, pan=0.12, decay=0.058)
        else:
            S.closed_hat(t, amp=0.18 * (1.0 if s8 % 4 == 0 else 0.68),
                         pan=(0.15 if step % 2 else -0.15))
        S.shaker(t, amp=0.085 if s8 in (0, 4) else 0.06, pan=(-0.26 if step % 2 else 0.26))
        if step % 2 == 0:
            S.tamb(t, amp=0.075, pan=0.28)
        t += 0.125
    for tt, m, dur, a in ((40.5, 36, 0.20, 0.40), (40.75, 43, 0.11, 0.34), (41.0, 36, 0.22, 0.41),
                          (41.5, 36, 0.20, 0.38), (41.75, 43, 0.11, 0.34)):
        S.bass(tt, m, dur, amp=a, drive=1.85, mid_mix=0.52, mid_cut=580.0, attack=0.006,
               release=0.06, decay=0.11, sustain=0.72)
    pool = ARP["Cadd9"]
    seq = [0, 2, 1, 3, 2, 4, 5, 4]
    vels = [0.95, 0.62, 0.78, 0.64, 0.90, 0.64, 0.80, 0.62]
    for k in range(16):
        tt = 40.0 + k * 0.125
        frac = k / 15.0
        S.pluck(tt, pool[seq[k % 8]], amp=0.222 * vels[k % 8] * (1.0 - 0.15 * frac),
                dur=0.28, decay=0.105, bright=1.10, pan=(0.36 if k % 2 else -0.36),
                rev=0.22, dly=0.28)

    # ---- copy-beat accents 40.5-41.5 (light, over the groove)
    # 40.5-40.56 tagline
    S.chime(40.52, 86, amp=0.125, dur=1.0, decay=0.30, pan=-0.22, rev=0.50, dly=0.34, bright=0.95)   # D6
    S.chime(40.53, 91, amp=0.110, dur=1.0, decay=0.28, pan=0.22, rev=0.50, dly=0.34, bright=0.95)    # G6
    # 41.0 URL + kick
    S.tick(41.0, 1567.98, amp=0.13, decay=0.012, partial=0.2, click=0.5, pan=0.14, rev=0.32, dly=0.22)
    S.chime(41.0, 84, amp=0.130, dur=1.0, decay=0.28, pan=-0.20, rev=0.50, dly=0.34, bright=1.0)     # C6
    S.chime(41.01, 88, amp=0.115, dur=1.0, decay=0.26, pan=0.20, rev=0.50, dly=0.34, bright=1.0)     # E6
    # 41.5 GitHub line
    S.chime(41.52, 81, amp=0.120, dur=1.0, decay=0.30, pan=-0.22, rev=0.50, dly=0.34, bright=0.95)   # A5
    S.chime(41.53, 84, amp=0.100, dur=1.0, decay=0.28, pan=0.22, rev=0.50, dly=0.34, bright=0.95)    # C6

    # ---- 42.0-43.0: Fmaj9 colour + three proof chips (42.0 / 42.08 / 42.16) + credit (42.5)
    S.whoosh(41.98, 0.30, amp=0.10, fc0=2800.0, fc1=900.0, peak_pos=0.4)
    S.pad("Fmaj9", 42.0, 1.0, rms=0.104, attack=0.06, release=0.34, cutoff=2000.0,
          cutoff_end=1600.0, rev=0.22, air=0.12, dly=0.04)
    S.bass(42.0, 29, 0.86, amp=0.38, drive=1.65, mid_mix=0.46, mid_cut=500.0,
           attack=0.01, release=0.18, decay=0.26, sustain=0.75)
    for i, m in enumerate([77, 81, 84, 88]):   # F5 A5 C6 E6
        S.chime(42.0 + 0.012 * i, m, amp=0.15 - 0.015 * i, dur=1.7, decay=0.44,
                pan=(-0.3 + 0.2 * i), rev=0.44, dly=0.26, shimmer=0.10)
    pool_f = ARP["Fmaj9"]
    for k in range(8):
        tt = 42.0 + k * 0.125
        frac = k / 7.0
        S.pluck(tt, pool_f[seq[k]], amp=0.145 * (1.0 - 0.3 * frac), dur=0.34, decay=0.15,
                bright=0.95 - 0.15 * frac, pan=(0.35 if k % 2 else -0.35), rev=0.20, dly=0.28)
    # three proof chips at 42.0, 42.08, 42.16 (ascending UI pings C6 -> D6 -> E6)
    for j, (tt, cz, gm) in enumerate(((42.0, 1046.50, 84), (42.08, 1174.66, 86), (42.16, 1318.51, 88))):
        lvl = 0.85 + 0.15 * j
        S.tick(tt, 3400.0, amp=0.15 * lvl, decay=0.0035, click=1.0, pan=(-0.12 + 0.12 * j), rev=0.20, dly=0.14)
        S.tick(tt, cz, amp=0.18 * lvl, decay=0.022, partial=0.25, click=0.5, pan=(0.16 - 0.12 * j), rev=0.20, dly=0.16)
        S.chime(tt, gm, amp=0.11 * lvl, dur=0.8, decay=0.15, bright=1.0, pan=(-0.25 + 0.25 * j), rev=0.28, dly=0.20)
    # 42.5 credit
    S.kick(42.5, 0.50, kind="main")
    S.chime(42.5, 81, amp=0.10, dur=1.2, decay=0.28, pan=-0.22, rev=0.42, dly=0.26, bright=0.95)   # A5
    S.chime(42.51, 84, amp=0.085, dur=1.2, decay=0.26, pan=0.22, rev=0.42, dly=0.26, bright=0.95)  # C6
    S.tick(42.5, 523.25, amp=0.085, decay=0.020, partial=0.2, click=0.4, pan=-0.10, rev=0.24, dly=0.16)

    # ---- 43.0 final Cadd9 resolution (breathing 43.0-43.5, master fade 43.42-43.985)
    S.whoosh(42.98, 0.28, amp=0.09, fc0=2600.0, fc1=850.0, peak_pos=0.4)
    S.pad("Cadd9", 43.0, 0.72, rms=0.086, attack=0.07, release=0.27, cutoff=1900.0,
          cutoff_end=1500.0, rev=0.30, air=0.12, dly=0.04)
    S.bass(43.0, 36, 0.66, amp=0.27, drive=1.6, mid_mix=0.44, mid_cut=480.0,
           attack=0.012, release=0.20, decay=0.28, sustain=0.72)
    for i, (m, a) in enumerate([(79, 0.100), (84, 0.090), (88, 0.078), (91, 0.068)]):
        S.chime(43.0 + 0.011 * i, m, amp=a, dur=1.9, decay=0.48, pan=(-0.28 + 0.18 * i),
                rev=0.46, dly=0.27, shimmer=0.10)
    pool_final = ARP["Cadd9"]
    for k, (off, idx, a) in enumerate(((0.0, 0, 0.100), (0.125, 4, 0.092), (0.25, 2, 0.083),
                                       (0.375, 5, 0.076), (0.5, 3, 0.065))):
        S.pluck(43.0 + off, pool_final[idx], amp=a, dur=0.5, decay=0.20, bright=0.9,
                pan=(0.3 if k % 2 else -0.3), rev=0.24, dly=0.34)

    # ---- sparkle grains across the finale, thinning out
    sp_notes = [96, 98, 100, 103, 105, 91, 108, 93]   # C7 D7 E7 G7 A7 G6 C8 A6
    sp_times = [40.16, 40.33, 40.47, 40.63, 40.80, 40.98, 41.20, 41.42,
                41.67, 41.89, 42.14, 42.38, 42.62, 42.87, 43.10, 43.28]
    for i, tt in enumerate(sp_times):
        frac = i / (len(sp_times) - 1)
        m = sp_notes[int(rng.integers(0, len(sp_notes)))]
        if tt >= 42.0 and m in (103, 105, 108):
            m -= 12
        S.sparkle(tt, m, amp=0.105 * (1.0 - 0.55 * frac), decay=0.26,
                  pan=float(rng.uniform(-0.65, 0.65)), rev=0.56, dly=0.32)


def midi_from_hz(f):
    return int(round(69.0 + 12.0 * math.log2(f / 440.0)))


def build_song(seed=SEED):
    S = Song(seed)
    S.prepare()

    sec_hook(S)
    sec_perf(S)
    sec_workflow(S)
    sec_privacy(S)
    sec_theme(S)
    sec_build(S)
    sec_finale(S)

    # ---- sidechain ducking from full kicks (pads + bass + light melody)
    full_kicks = [t for (t, w) in S.kick_times if w >= 0.99]
    all_kicks = [(t, w) for (t, w) in S.kick_times]
    # build weighted envelope: full kicks depth 1.0, soft kicks 0.5
    env_full = compute_duck_env(full_kicks, depth=1.0, tau=0.105, attack=0.004, length_s=0.6)
    soft_only = [t for (t, w) in all_kicks if w < 0.99]
    env_soft = compute_duck_env(soft_only, depth=1.0, tau=0.10, attack=0.004, length_s=0.6)
    shape = 1.0 - np.maximum(1.0 - env_full, 0.55 * (1.0 - env_soft))
    # final duck gains by stem
    S.stems["harmony"] *= 1.0 - 0.42 * (1.0 - shape)
    S.stems["bass"] *= 1.0 - 0.24 * (1.0 - shape)
    S.stems["melody"] *= 1.0 - 0.10 * (1.0 - shape)

    # ---- reverb + delay returns -> fx stem (ambience)
    ir = make_reverb_ir(S.rng, t60=1.8, length=2.4, predelay=0.024, lp=5200.0, hp=230.0)
    wet = np.zeros((2, N))
    for ch in range(2):
        wet[ch] = signal.fftconvolve(S.rev[ch], ir[ch], mode="full")[:N]
    delay_out = apply_delay(S.dly, S.rng)
    S.stems["fx"] += wet * 1.20 + delay_out

    # ---- musical end fade (43.42 -> 43.985), exact zeros at the end
    fade = np.ones(N)
    i0 = int(43.42 * SR)
    i1 = int(43.985 * SR)
    x = np.linspace(0.0, 1.0, i1 - i0)
    fade[i0:i1] = (0.5 + 0.5 * np.cos(np.pi * x)) ** 1.15
    fade[i1:] = 0.0
    for k in S.stems:
        S.stems[k] *= fade[None, :]
    # exact zero at both ends of every stem
    for k in S.stems:
        S.stems[k][:, 0] = 0.0
        S.stems[k][:, -1] = 0.0
    return S


# ----------------------------------------------------------------------------
# Mastering
# ----------------------------------------------------------------------------

def highpass(x, fc=26.0, order=2):
    sos = signal.butter(order, fc, btype="high", fs=SR, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


def _rbj_peak(f0, gain_db, q):
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * f0 / SR
    alpha = math.sin(w0) / (2.0 * q)
    b = np.array([1.0 + alpha * A, -2.0 * math.cos(w0), 1.0 - alpha * A])
    a = np.array([1.0 + alpha / A, -2.0 * math.cos(w0), 1.0 - alpha / A])
    return np.r_[b / a[0], a / a[0]]


def _rbj_shelf(f0, gain_db, kind="high", slope=0.75):
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * f0 / SR
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / 2.0 * math.sqrt((A + 1.0 / A) * (1.0 / slope - 1.0) + 2.0)
    sq = 2.0 * math.sqrt(A) * alpha
    if kind == "low":
        b0 = A * ((A + 1) - (A - 1) * cw + sq)
        b1 = 2 * A * ((A - 1) - (A + 1) * cw)
        b2 = A * ((A + 1) - (A - 1) * cw - sq)
        a0 = (A + 1) + (A - 1) * cw + sq
        a1 = -2 * ((A - 1) + (A + 1) * cw)
        a2 = (A + 1) + (A - 1) * cw - sq
    else:
        b0 = A * ((A + 1) + (A - 1) * cw + sq)
        b1 = -2 * A * ((A - 1) + (A + 1) * cw)
        b2 = A * ((A + 1) + (A - 1) * cw - sq)
        a0 = (A + 1) - (A - 1) * cw + sq
        a1 = 2 * ((A - 1) - (A + 1) * cw)
        a2 = (A + 1) - (A - 1) * cw - sq
    b = np.array([b0, b1, b2]) / a0
    a = np.array([a0, a1, a2]) / a0
    return np.r_[b, a]


def master_tone_eq(x):
    """Gentle mastering tilt: tame sub weight and low-mid build-up, open presence / air."""
    # low shelf -2.2 dB @ 100 Hz, low-mid dip -1.2 dB @ 330 Hz (Q 0.8),
    # presence bell +3.8 dB @ 2.8 kHz (Q 0.65), high shelf +2.2 dB @ 6.0 kHz
    lsf = _rbj_shelf(100.0, -2.2, "low", 0.75)
    mid = _rbj_peak(330.0, -1.2, 0.80)
    pk = _rbj_peak(2800.0, 3.8, 0.65)
    hsf = _rbj_shelf(6000.0, 2.2, "high", 0.75)
    y = signal.lfilter(lsf[:3], lsf[3:], x, axis=-1)
    y = signal.lfilter(mid[:3], mid[3:], y, axis=-1)
    y = signal.lfilter(pk[:3], pk[3:], y, axis=-1)
    y = signal.lfilter(hsf[:3], hsf[3:], y, axis=-1)
    return y


def bus_compressor(x, thr_db, ratio=2.0, knee_db=6.0, attack_ms=14.0, release_ms=160.0):
    """Gentle stereo-linked feed-forward peak/RMS bus compressor."""
    peak = np.max(np.abs(x), axis=0)
    a_att = math.exp(-1.0 / (attack_ms * 0.001 * SR))
    a_rel = math.exp(-1.0 / (release_ms * 0.001 * SR))
    env_a = signal.lfilter([1.0 - a_att], [1.0, -a_att], peak)
    env_r = signal.lfilter([1.0 - a_rel], [1.0, -a_rel], peak)
    env = np.maximum(env_a, env_r)
    level_db = 20.0 * np.log10(np.maximum(env, 1e-9))
    over = level_db - thr_db
    slope = (1.0 / ratio - 1.0)
    gr = np.zeros_like(over)
    k2 = knee_db / 2.0
    mid = (over > -k2) & (over < k2)
    hi = over >= k2
    gr[mid] = slope * (over[mid] + k2) ** 2 / (2.0 * knee_db)
    gr[hi] = slope * over[hi]
    # smooth the control signal
    a_s = math.exp(-1.0 / (0.040 * SR))
    gr = signal.lfilter([1.0 - a_s], [1.0, -a_s], gr)
    gain = 10.0 ** (gr / 20.0)
    bus_compressor.last_gain = gain  # shared gain curve (for mastered stems)
    return x * gain[None, :], gr


def limiter(x, ceiling_lin, lookahead_ms=4.0):
    """Transparent look-ahead brickwall limiter (centered min-filter + box smoothing)."""
    peak = np.max(np.abs(x), axis=0)
    need = np.minimum(1.0, ceiling_lin / np.maximum(peak, 1e-12))
    w = max(1, int(lookahead_ms * 0.001 * SR))
    gmin = ndimage.minimum_filter1d(need, size=2 * w + 1, mode="nearest")
    g = ndimage.uniform_filter1d(gmin, size=2 * w + 1, mode="nearest")
    g = np.minimum(g, need)  # numerical safety
    return x * g[None, :], g


def master(stems_sum, target_lufs=TARGET_LUFS, tp_ceiling_db=TP_CEILING_DB, verbose=True):
    """HP -> gentle bus comp -> loudness-targeted look-ahead limiter -> final trim."""
    x = master_tone_eq(highpass(stems_sum, 26.0))
    l0 = integrated_lufs(x)
    # gentle glue: threshold ~ 2.5 dB above dry loudness, 2:1, soft knee
    thr = l0 + 2.5
    y, gr = bus_compressor(x, thr_db=thr, ratio=2.0, knee_db=6.0, attack_ms=14.0, release_ms=160.0)
    gain_comp = bus_compressor.last_gain
    comp_stats = dict(dry_lufs=l0, threshold_db=thr, max_gr_db=float(-np.min(gr)),
                      mean_gr_active_db=float(-np.mean(gr[gr < -0.05])) if np.any(gr < -0.05) else 0.0)
    # scale so that the limited signal is near target, then iterate the ceiling
    ly = integrated_lufs(y)
    x_scaled = y * db2lin(target_lufs - ly + 0.3)
    C = db2lin(tp_ceiling_db)
    out = None
    for it in range(12):
        lim, g = limiter(x_scaled, C)
        l_lim = integrated_lufs(lim)
        gf = db2lin(target_lufs - l_lim)
        cand = lim * gf
        tp = true_peak_db(cand)
        if verbose:
            print(f"  [master] iter {it}: C={lin2db(C):+.2f} dBFS  LUFS(pre-trim)={l_lim:.2f}  "
                  f"trim={lin2db(gf):+.2f} dB  TP={tp:+.2f} dBTP  maxGR={lin2db(np.min(g)):+.2f} dB")
        if tp <= tp_ceiling_db + 0.01:
            out = cand
            lim_gr = g
            break
        C *= db2lin(-(tp - tp_ceiling_db + 0.06))
    if out is None:
        out = cand
        lim_gr = g
    lfin = integrated_lufs(out)
    # final tiny trim to land exactly on target
    trim = db2lin(target_lufs - lfin)
    out = out * trim
    # linear/static part of the chain, so mastered stems can be produced
    g_static = (target_lufs - ly + 0.3)  # dB, was applied to y before limiting
    chain = dict(g_comp=gain_comp, pre_gain_db=g_static, lim_gain=lim_gr, trim=gf * trim,
                 ceiling_db=float(lin2db(C)))
    stats = dict(comp=comp_stats, limiter_max_gr_db=float(lin2db(np.min(lim_gr))),
                 limiter_mean_gr_db=float(lin2db(np.mean(lim_gr))),
                 lufs=integrated_lufs(out), tp=true_peak_db(out),
                 sample_peak=sample_peak_db(out))
    return out, stats, chain


# ----------------------------------------------------------------------------
# I/O
# ----------------------------------------------------------------------------

def quantize(x, bits=24, dither=True, rng=None):
    """Float (-1..1) stereo -> int PCM with TPDF dither at LSB level."""
    if rng is None:
        rng = np.random.default_rng(SEED + bits)
    full = float(2 ** (bits - 1) - 1)
    y = x * full
    if dither:
        u1 = rng.random(x.shape) - 0.5
        u2 = rng.random(x.shape) - 0.5
        y = y + (u1 + u2)
    q = np.round(y)
    q = np.clip(q, -2 ** (bits - 1), 2 ** (bits - 1) - 1).astype(np.int64)
    return q


def write_wav(path, x, bits=24, dither=True, seed=SEED):
    """Write stereo float signal (-1..1) as 16/24-bit PCM WAV using the stdlib."""
    assert x.shape[0] == 2
    q = quantize(x.T, bits=bits, dither=dither, rng=np.random.default_rng(seed + bits))  # (n, 2)
    if bits == 16:
        data = q.astype("<i2").tobytes()
    elif bits == 24:
        v = q.astype("<i4").reshape(-1)
        b = v.view(np.uint8).reshape(-1, 4)[:, :3]
        data = np.ascontiguousarray(b).tobytes()
    else:
        raise ValueError(bits)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(bits // 8)
        w.setframerate(SR)
        w.writeframes(data)
    return q


def read_wav(path):
    with wave.open(path, "rb") as w:
        nch = w.getnchannels()
        sw = w.getsampwidth()
        sr = w.getframerate()
        nf = w.getnframes()
        raw = w.readframes(nf)
    if sw == 2:
        a = np.frombuffer(raw, dtype="<i2").reshape(-1, nch) / float(2 ** 15)
    elif sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        v = np.zeros((b.shape[0], 4), dtype=np.uint8)
        v[:, :3] = b
        raw24 = v.view("<i4")[:, 0]
        signed = (raw24 << 8) >> 8                        # sign-extend 24-bit -> int32
        a = signed.astype(np.float64) / float(2 ** 23)
        a = a.reshape(-1, nch)
    elif sw == 4:
        a = np.frombuffer(raw, dtype="<i4").reshape(-1, nch) / float(2 ** 31)
    else:
        raise ValueError(sw)
    return a.T, sr


# ----------------------------------------------------------------------------
# QA
# ----------------------------------------------------------------------------

def run_cmd(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:  # pragma: no cover
        return -1, "", str(e)


def ffprobe_info(path):
    rc, out, err = run_cmd(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                            "stream=codec_name,sample_fmt,sample_rate,channels,bits_per_sample,duration,"
                            "duration_ts,time_base,nb_frames,bit_rate:format=duration,size,bit_rate",
                            "-of", "json", path])
    return rc, out, err


def ebur128_measure(path):
    rc, out, err = run_cmd(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                            "ebur128=peak=true", "-f", "null", "-"])
    txt = err
    summary = txt.split("Summary:")[-1] if "Summary:" in txt else txt
    res = {}
    import re
    for key, pat in (("I", r"I:\s+(-?[\d.]+)\s+LUFS"), ("LRA", r"LRA:\s+(-?[\d.]+)\s+LU"),
                     ("TP", r"Peak:\s+(-?[\d.]+)\s+dBFS")):
        m = re.search(pat, summary)
        if m:
            res[key] = float(m.group(1))
    return res, txt


def analyze_mix(stems, out, pre_stats):
    """Print and return a dictionary of QA-related numbers."""
    rep = {}
    rep["n_samples"] = int(out.shape[1])
    rep["lufs_own"] = integrated_lufs(out)
    rep["tp_own"] = true_peak_db(out)
    rep["sample_peak_own"] = sample_peak_db(out)
    rep["dc_offset_l_r"] = [float(np.mean(out[0])), float(np.mean(out[1]))]
    # transition click check: max abs sample-to-sample jump
    d = np.abs(np.diff(out, axis=1))
    rep["max_abs_diff_per_sample"] = float(np.max(d))
    # correlation between L and R (mono compatibility)
    l, r = out[0], out[1]
    rep["lr_correlation"] = float(np.corrcoef(l, r)[0, 1])
    mid = 0.5 * (l + r)
    side = 0.5 * (l - r)
    rep["mid_rms_db"] = float(lin2db(math.sqrt(float(np.mean(mid ** 2)))))
    rep["side_rms_db"] = float(lin2db(math.sqrt(float(np.mean(side ** 2)))))
    # mono fold-down loudness vs stereo
    rep["mono_fold_lufs"] = integrated_lufs(np.stack([mid * math.sqrt(2.0), mid * math.sqrt(2.0)]))
    # start / end silence and fade checks
    rep["head_rms_db_first_50ms"] = float(lin2db(math.sqrt(float(np.mean(out[:, : int(0.05 * SR)] ** 2)))))
    rep["last_50ms_peak"] = float(np.max(np.abs(out[:, -int(0.05 * SR):])))
    rep["last_sample_abs"] = float(np.max(np.abs(out[:, -1])))
    rep["first_sample_abs"] = float(np.max(np.abs(out[:, 0])))
    # tail fade: find last sample above -60 dBFS
    env = np.max(np.abs(out), axis=0)
    above = np.where(env > 1e-3)[0]
    rep["last_above_-60dB_s"] = float(above[-1] / SR) if len(above) else 0.0
    # per-section momentary loudness snapshots and stem RMS share
    snaps = {}
    for name, tc in (("0.9", 0.9), ("2.7", 2.7), ("4.6", 4.6), ("5.4", 5.4), ("6.8", 6.8),
                     ("8.3", 8.3), ("9.8", 9.8), ("11.6", 11.6), ("12.6", 12.6), ("14.6", 14.6),
                     ("16.6", 16.6), ("18.6", 18.6), ("19.6", 19.6), ("21.2", 21.2),
                     ("22.4", 22.4), ("24.4", 24.4), ("25.6", 25.6), ("26.6", 26.6),
                     ("28.6", 28.6), ("29.6", 29.6), ("31.6", 31.6), ("33.4", 33.4),
                     ("34.6", 34.6), ("36.6", 36.6), ("38.4", 38.4), ("39.6", 39.6),
                     ("40.6", 40.6), ("41.6", 41.6), ("42.6", 42.6), ("43.4", 43.4), ("43.8", 43.8)):
        snaps[name] = momentary_lufs_at(out, tc)
    rep["momentary"] = snaps
    ts, st = short_term_series(out)
    rep["short_term_max"] = float(np.max(st))
    rep["short_term_at_max_s"] = float(ts[int(np.argmax(st))])
    # stem levels (pre-master)
    rep["stem_rms_db_premaster"] = {k: float(lin2db(math.sqrt(float(np.mean(v ** 2))))) for k, v in stems.items()}
    rep["pre_master"] = pre_stats
    return rep


def write_analysis_png(path, x):
    """Optional (--png) visual QA sheet: waveform, spectrogram, 3 s short-term loudness."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from scipy import signal as _sig
    except Exception as e:  # pragma: no cover
        print(f"  skipped analysis PNG (matplotlib unavailable: {e})")
        return
    fig, axes = plt.subplots(3, 1, figsize=(16, 10), sharex=True,
                             gridspec_kw={"height_ratios": [1.2, 2.0, 1.2]})
    step = 480
    L = (x.shape[1] // step) * step
    env = np.max(np.abs(x[:, :L]).reshape(2, -1, step), axis=(0, 2))
    axes[0].fill_between(np.arange(len(env)) * step / SR, -env, env, color="#8b0000", lw=0)
    axes[0].set_ylim(-1, 1)
    axes[0].set_ylabel("amplitude")
    axes[0].set_title("Bloodlite launch master - waveform / spectrogram / short-term loudness (3 s)")
    f, tt, S = _sig.spectrogram(np.sqrt((x ** 2).mean(axis=0)), fs=SR, nperseg=4096, noverlap=3072)
    im = axes[1].pcolormesh(tt, f, 10 * np.log10(S + 1e-14), shading="auto", cmap="magma", vmin=-110, vmax=-30)
    axes[1].set_yscale("log")
    axes[1].set_ylim(25, 18000)
    axes[1].set_yticks([30, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000])
    axes[1].set_yticklabels(["30", "60", "120", "250", "500", "1k", "2k", "4k", "8k", "16k"])
    axes[1].set_ylabel("Hz")
    plt.colorbar(im, ax=axes[1], pad=0.01, label="dB")
    ts, st = short_term_series(x)
    axes[2].plot(ts, st, color="#222", lw=2)
    axes[2].set_ylim(-28, -10)
    axes[2].grid(alpha=0.3)
    axes[2].set_ylabel("LUFS (3 s short-term)")
    for ax in axes:
        for bx in (0, 5, 11, 19, 26, 34, 40, 44):
            ax.axvline(bx, color="#0066cc", lw=0.8, ls="--", alpha=0.6)
        ax.set_xlim(0, DUR)
    axes[2].set_xticks(np.arange(0, DUR + 0.5, 2))
    plt.tight_layout()
    plt.savefig(path, dpi=95)
    plt.close(fig)


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Generate the Bloodlite launch soundtrack.")
    ap.add_argument("--no-stems", action="store_true", help="skip writing stem WAVs")
    ap.add_argument("--no-mp3", action="store_true", help="skip writing the preview MP3")
    ap.add_argument("--no-aac", action="store_true", help="skip writing the AAC-LC .m4a")
    ap.add_argument("--bits", type=int, default=24, choices=(16, 24), help="master bit depth")
    ap.add_argument("--png", action="store_true", help="also write bloodlite-launch-analysis.png (needs matplotlib)")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    t0 = time.time()
    print("Synthesizing Bloodlite launch soundtrack ...")
    S = build_song(args.seed)
    names = ("drums", "bass", "harmony", "melody", "fx")
    mix = sum(S.stems[k] for k in names)
    # do not let the raw sum clip the float pipeline
    print(f"  stems rendered in {time.time() - t0:.1f}s; pre-master peak={sample_peak_db(mix):+.2f} dBFS, "
          f"LUFS={integrated_lufs(mix):.2f}")

    m, pre_stats, chain = master(mix)
    # final safety: exact zeros at the edges (DC is already removed by the 26 Hz high-pass)
    m[:, 0] = 0.0
    m[:, -1] = 0.0
    # hard guard against overs
    if sample_peak_db(m) > -0.5:
        raise RuntimeError("master peak unexpectedly high")

    write_wav(OUT_WAV, m, bits=args.bits, dither=True, seed=args.seed)
    print(f"  wrote {OUT_WAV} ({os.path.getsize(OUT_WAV) / 1e6:.2f} MB, {args.bits}-bit)")

    # read back the quantized file and analyze that (ground truth)
    back, sr = read_wav(OUT_WAV)
    rep = analyze_mix(S.stems, back, pre_stats)
    print(f"  samples={rep['n_samples']} sr={sr} LUFS(own)={rep['lufs_own']:.2f} "
          f"TP(own)={rep['tp_own']:.2f} dBTP peak(own)={rep['sample_peak_own']:.2f} dBFS")
    print(f"  L/R corr={rep['lr_correlation']:.3f}  mid/side={rep['mid_rms_db']:.1f}/{rep['side_rms_db']:.1f} dB  "
          f"mono-fold LUFS={rep['mono_fold_lufs']:.2f}")
    print(f"  DC={rep['dc_offset_l_r'][0]:+.2e}/{rep['dc_offset_l_r'][1]:+.2e}  "
          f"first={rep['first_sample_abs']:.1e} last={rep['last_sample_abs']:.1e}  "
          f"last > -60 dBFS at {rep['last_above_-60dB_s']:.3f}s")
    for k, v in rep["momentary"].items():
        print(f"    momentary @{k}s: {v:.1f} LUFS")

    # ---- mastered stems: same shared chain as the mix, so the 5 files sum back to the master ----
    if not args.no_stems:
        os.makedirs(STEM_DIR, exist_ok=True)
        g_total = db2lin(chain["pre_gain_db"]) * chain["lim_gain"] * chain["trim"]
        stem_sum = np.zeros((2, N))
        for i, k in enumerate(names):
            z = master_tone_eq(highpass(S.stems[k], 26.0)) * chain["g_comp"][None, :]
            z = z * g_total[None, :]
            z[:, 0] = 0.0
            z[:, -1] = 0.0
            stem_sum += z
            write_wav(os.path.join(STEM_DIR, f"{k}.wav"), z, bits=24, dither=True, seed=args.seed + 17 + i)
            print(f"    stem {k:8s} rms={lin2db(math.sqrt(float(np.mean(z ** 2)))):+.1f} dBFS  "
                  f"peak={sample_peak_db(z):+.2f} dBFS")
        print(f"  wrote 5 mastered stems to {STEM_DIR}; sum-vs-master max |err| (pre-quantization) = "
              f"{np.max(np.abs(stem_sum - m)):.2e}")

    if args.png:
        write_analysis_png(os.path.join(HERE, "bloodlite-launch-analysis.png"), back)
        print("  wrote bloodlite-launch-analysis.png")

    # ---- preview mp3 ----
    if not args.no_mp3 and shutil.which("ffmpeg"):
        rc, o, e = run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", OUT_WAV,
                            "-codec:a", "libmp3lame", "-b:a", "320k", OUT_MP3])
        if rc == 0:
            print(f"  wrote {OUT_MP3} ({os.path.getsize(OUT_MP3) / 1e6:.2f} MB, 320 kbps)")
        else:
            print("  mp3 encode failed:", e[-300:])

    # ---- AAC-LC 256 kbps .m4a (48 kHz stereo, faststart) ----
    if not args.no_aac and shutil.which("ffmpeg"):
        rc, o, e = run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", OUT_WAV,
                            "-c:a", "aac", "-profile:a", "aac_low", "-b:a", "256k",
                            "-ar", "48000", "-ac", "2", "-movflags", "+faststart", OUT_M4A])
        if rc == 0:
            print(f"  wrote {OUT_M4A} ({os.path.getsize(OUT_M4A) / 1e6:.2f} MB, AAC-LC 256 kbps faststart)")
            rc2, o2, e2 = run_cmd(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                   "stream=codec_name,profile,sample_rate,channels,bit_rate,duration:format=duration,size,bit_rate",
                                   "-of", "default=nw=1", OUT_M4A])
            if rc2 == 0:
                print("  m4a ffprobe:", " | ".join(line.strip() for line in o2.splitlines() if line.strip()))
        else:
            print("  aac encode failed:", e[-300:])

    # ---- external QA: ffprobe + ffmpeg ebur128 ----
    rc, probe, err = ffprobe_info(OUT_WAV)
    if rc == 0:
        print("ffprobe:", " ".join(probe.split()))
    else:
        print("ffprobe failed:", err)
    ebur, txt = ebur128_measure(OUT_WAV)
    print("ffmpeg ebur128 summary:", ebur)
    print(f"Total time: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
