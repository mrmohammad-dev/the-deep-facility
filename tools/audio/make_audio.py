"""Synthesises every sound in the game: effects, ambiences, music and wordless voices.

All audio is original and generated from code (numpy/scipy), then encoded to Ogg
Vorbis with ffmpeg.  Run: python3 tools/audio/make_audio.py
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import wave

import numpy as np
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "audio")
SR = 44100
RNG = np.random.default_rng(1411)


# ------------------------------------------------------------------ toolbox
def n_of(dur):
    return int(round(dur * SR))


def tt(dur):
    return np.arange(n_of(dur)) / SR


def noise(dur):
    return RNG.standard_normal(n_of(dur)) * 0.33


def _sos(kind, f, order=2):
    return signal.butter(order, f, btype=kind, fs=SR, output="sos")


def lp(x, f, order=2):
    return signal.sosfilt(_sos("lowpass", min(f, SR * 0.45), order), x)


def hp(x, f, order=2):
    return signal.sosfilt(_sos("highpass", f, order), x)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(_sos("bandpass", [lo, min(hi, SR * 0.45)], order), x)


def peak(x, f, bw):
    b, a = signal.iirpeak(f, max(0.5, f / bw), fs=SR)
    return signal.lfilter(b, a, x)


def phase_of(freq, n=None):
    f = np.full(n, freq, float) if np.isscalar(freq) else np.asarray(freq, float)
    return np.cumsum(f) / SR


def sine(freq, dur, phase=0.0):
    return np.sin(2 * np.pi * (phase_of(freq, n_of(dur)) + phase))


def saw(freq, dur):
    p = phase_of(freq, n_of(dur))
    return 2.0 * (p - np.floor(p + 0.5))


def ad(dur, attack=0.005, decay=None, power=1.0):
    """Attack-decay envelope; decay is the exponential time constant."""
    t = tt(dur)
    e = np.clip(t / max(attack, 1e-4), 0, 1) ** power
    if decay:
        e = e * np.exp(-np.maximum(t - attack, 0) / decay)
    return e


def asr(dur, attack, release):
    t = tt(dur)
    e = np.clip(t / max(attack, 1e-4), 0, 1)
    return e * np.clip((dur - t) / max(release, 1e-4), 0, 1)


def pad_to(x, n):
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros(n - len(x))])


def mixdown(parts, dur=None):
    """parts: list of (start_seconds, signal, gain)."""
    end = max(n_of(s) + len(x) for s, x, _ in parts)
    if dur is not None:
        end = n_of(dur)
    out = np.zeros(end)
    for s, x, g in parts:
        i = n_of(s)
        if i >= end:
            continue
        j = min(end, i + len(x))
        out[i:j] += x[:j - i] * g
    return out


def impulse(rt, tone=4200.0, seed=1):
    rng = np.random.default_rng(seed)
    t = tt(rt)
    ir = rng.standard_normal(len(t)) * np.exp(-6.9 * t / rt)
    ir = lp(ir, tone)
    ir[: n_of(0.012)] *= 0.15
    return ir / (np.sqrt(np.sum(ir * ir)) + 1e-9)


def reverb(x, rt=1.6, wet=0.3, tone=4200.0, seed=1):
    ir = impulse(rt, tone, seed)
    tail = signal.fftconvolve(x, ir)
    out = tail * wet
    out[: len(x)] += x * (1.0 - wet * 0.5)
    return out


def stereo(x, rt=2.0, wet=0.3, tone=4200.0, seed=10):
    left = reverb(x, rt, wet, tone, seed)
    right = reverb(x, rt, wet, tone, seed + 1)
    return np.stack([left, right], axis=1)


def loopify(x, length, fade=1.5):
    """Turn a signal longer than `length` into a seamless loop of `length` seconds."""
    n, f = n_of(length), n_of(fade)
    if x.ndim == 1:
        x = pad_to(x, n + f)
    else:
        x = np.stack([pad_to(x[:, i], n + f) for i in range(x.shape[1])], axis=1)
    out = x[:n].copy()
    ramp = np.linspace(0, 1, f)
    if x.ndim == 2:
        ramp = ramp[:, None]
    out[:f] = x[:f] * np.sqrt(ramp) + x[n:n + f] * np.sqrt(1 - ramp)
    return out


def norm(x, level=0.85):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * level


def fade_edges(x, fin=0.003, fout=0.02):
    x = x.copy()
    a, b = n_of(fin), n_of(fout)
    a, b = min(a, len(x)), min(b, len(x))
    ra, rb = np.linspace(0, 1, a), np.linspace(1, 0, b)
    if x.ndim == 2:
        ra, rb = ra[:, None], rb[:, None]
    x[:a] *= ra
    x[len(x) - b:] *= rb
    return x


def write(rel, x, level=0.85, q=4, loop=False):
    x = np.asarray(x, float)
    x = norm(x, level)
    if not loop:
        x = fade_edges(x)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    path = os.path.join(OUT, rel + ".ogg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        name = tmp.name
    with wave.open(name, "wb") as w:
        w.setnchannels(1 if pcm.ndim == 1 else pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", name, "-c:a", "libvorbis", "-q:a", str(q),
                    "-map_metadata", "-1", path], check=True)
    os.remove(name)


# ------------------------------------------------------------------ effects
def thump(f0, f1, dur=0.18, decay=0.05):
    f = f1 + (f0 - f1) * np.exp(-tt(dur) / 0.025)
    return np.sin(2 * np.pi * phase_of(f)) * ad(dur, 0.002, decay)


def ring(freqs, dur, decay, amps=None):
    amps = amps or [1.0 / (i + 1) for i in range(len(freqs))]
    out = np.zeros(n_of(dur))
    for f, a in zip(freqs, amps):
        out += sine(f, dur, RNG.random()) * ad(dur, 0.001, decay * (1.0 if f < 900 else 0.6)) * a
    return out


def click(dur=0.02, lo=1500, hi=7000):
    return bp(noise(dur), lo, hi) * ad(dur, 0.0005, dur / 4)


def step_concrete(i):
    body = thump(120 + i * 8, 58, 0.16, 0.04)
    grit = bp(noise(0.16), 500 + i * 60, 3200) * ad(0.16, 0.002, 0.028)
    heel = mixdown([(0, body, 1.0), (0, grit, 0.9), (0.055 + i * 0.004, bp(noise(0.08), 900, 4000) * ad(0.08, 0.002,
                                                                                                        0.015), 0.35)])
    return reverb(heel, 0.5, 0.18, 3500, 3)


def step_metal(i):
    body = thump(160, 90, 0.2, 0.035)
    clang = ring([310 + i * 23, 742 + i * 31, 1273, 1980 - i * 40], 0.3, 0.07, [0.5, 0.35, 0.22, 0.12])
    grit = bp(noise(0.08), 1200, 5000) * ad(0.08, 0.001, 0.018)
    return reverb(mixdown([(0, body, 0.9), (0.004, clang, 0.5), (0, grit, 0.5)]), 0.8, 0.22, 4500, 4)


def step_snow(i):
    dur = 0.22
    out = np.zeros(n_of(dur))
    for _ in range(90):
        s = RNG.integers(0, len(out) - 400)
        out[s:s + 300] += RNG.standard_normal(300) * np.exp(-np.arange(300) / (30 + i * 10)) * RNG.random()
    out = bp(out, 700, 6500) * ad(dur, 0.02, 0.07)
    return mixdown([(0, out, 0.8), (0, thump(90, 50, 0.14, 0.04), 0.6)])


def step_wood(i):
    body = thump(190 - i * 14, 95, 0.18, 0.045)
    knock = ring([238 + i * 17, 505, 846], 0.18, 0.035, [0.6, 0.3, 0.15])
    creak = bp(saw(np.linspace(340 + i * 30, 290, n_of(0.14)), 0.14), 600, 2400) * asr(0.14, 0.05, 0.08)
    return reverb(mixdown([(0, body, 0.9), (0, knock, 0.6), (0.04, creak, 0.04 * i)]), 0.45, 0.16, 3000, 5)


def step_rock(i):
    grit = bp(noise(0.2), 1500 + i * 200, 7000) * ad(0.2, 0.004, 0.035)
    chime = ring([1870 + i * 211, 2940 + i * 97], 0.4, 0.09, [0.25, 0.16])
    return reverb(mixdown([(0, thump(100, 52, 0.18, 0.05), 1.0), (0, grit, 0.7), (0.01, chime, 0.18)]), 1.4, 0.3,
                  6000, 6)


def creak(dur, f0, f1, depth=1.0):
    f = np.linspace(f0, f1, n_of(dur)) * (1 + 0.06 * depth * lp(noise(dur), 14) * 6)
    x = bp(saw(f, dur), 300, 3200)
    am = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * phase_of(np.linspace(23, 41, n_of(dur)))))
    return x * lp(am, 200) * asr(dur, dur * 0.25, dur * 0.35)


def door(closing=False):
    scrape = bp(noise(0.9), 180, 1400) * asr(0.9, 0.12, 0.25)
    rumble = lp(noise(0.9), 140) * asr(0.9, 0.08, 0.3) * 4
    clunk = mixdown([(0, thump(140, 45, 0.35, 0.09), 1.0), (0, ring([193, 402, 681], 0.4, 0.09), 0.35),
                     (0, click(0.04, 800, 5000), 0.5)])
    if closing:
        parts = [(0, creak(0.5, 190, 120), 0.3), (0, scrape[: n_of(0.45)], 0.5), (0.45, clunk, 1.1)]
    else:
        parts = [(0, click(0.03, 900, 4000), 0.6), (0.06, thump(170, 80, 0.2, 0.05), 0.5), (0.14, scrape, 0.55),
                 (0.14, rumble, 0.35), (0.3, creak(0.55, 150, 230), 0.22), (1.0, clunk, 0.55)]
    return reverb(mixdown(parts), 1.4, 0.28, 3600, 7)


def door_locked():
    hit = mixdown([(0, thump(210, 110, 0.12, 0.03), 1.0), (0, ring([415, 903, 1510], 0.14, 0.03), 0.4)])
    buzz = lp(np.sign(sine(118, 0.22)), 900) * asr(0.22, 0.01, 0.05)
    return reverb(mixdown([(0, hit, 0.9), (0.13, hit, 0.6), (0.3, buzz, 0.28)]), 0.7, 0.2, 3500, 8)


def beep(f, dur=0.07):
    return (sine(f, dur) + 0.2 * sine(f * 3, dur)) * asr(dur, 0.003, 0.02)


def keypad_ok():
    return reverb(mixdown([(0, beep(880, 0.09), 1), (0.1, beep(1175, 0.09), 1), (0.2, beep(1568, 0.18), 1)]), 0.5,
                  0.15, 6000, 9)


def keypad_fail():
    x = lp(np.sign(sine(152, 0.42)) + np.sign(sine(157, 0.42)), 1400)
    return x * asr(0.42, 0.005, 0.05) * (0.6 + 0.4 * (sine(9, 0.42) > 0))


def breaker():
    x = mixdown([(0, click(0.015, 1800, 8000), 1.0), (0.008, thump(260, 90, 0.16, 0.04), 1.0),
                 (0.012, ring([523, 1189, 2310], 0.3, 0.06), 0.4)])
    return reverb(x, 0.9, 0.25, 5000, 10)


def sparks(dur, rate):
    out = np.zeros(n_of(dur))
    for _ in range(int(rate * dur)):
        s = RNG.integers(0, max(1, len(out) - 200))
        out[s:s + 160] += RNG.standard_normal(160) * np.exp(-np.arange(160) / 24) * RNG.random()
    return hp(out, 2500)


def breaker_trip():
    boom = mixdown([(0, thump(180, 34, 0.9, 0.3), 1.0), (0, lp(noise(0.5), 900) * ad(0.5, 0.001, 0.1), 0.9),
                    (0, ring([97, 233, 517], 1.2, 0.35), 0.45)])
    return reverb(mixdown([(0, boom, 1.0), (0.02, sparks(0.7, 160) * ad(0.7, 0.001, 0.22), 0.8)]), 2.2, 0.4, 3800, 11)


def engine(dur, rate):
    """Diesel chug: rate (Hz array or scalar) is the firing frequency."""
    r = np.full(n_of(dur), rate, float) if np.isscalar(rate) else rate
    p = phase_of(r)
    pulses = np.exp(-((p % 1.0) * 7.0))
    body = lp(noise(dur), 620) * pulses * 3.0
    hum = sum(sine(r * k, dur) / k for k in (1, 2, 3, 5))
    return body + hum * 0.25 + lp(noise(dur), 130) * 1.6


def generator_start():
    rate = np.concatenate([np.full(n_of(0.9), 5.0), np.linspace(5.0, 14.0, n_of(1.6)), np.full(n_of(1.0), 14.0)])
    rate = pad_to(rate, n_of(3.5))
    rate[n_of(3.5) - 1] = 14.0
    x = engine(3.5, rate) * asr(3.5, 0.05, 0.8)
    whine = sine(np.linspace(60, 420, n_of(3.5)), 3.5) * asr(3.5, 1.2, 0.8) * 0.18
    crank = mixdown([(i * 0.2, thump(130, 70, 0.14, 0.035), 0.8) for i in range(5)], 3.5)
    return reverb(x * 0.6 + whine + crank, 1.6, 0.25, 2800, 12)


def pickup():
    x = mixdown([(0, ring([784, 1568], 0.6, 0.18, [1, 0.2]), 0.8), (0.09, ring([1175, 2350], 0.7, 0.22, [1, 0.15]),
                                                                        0.7)])
    return reverb(x, 1.2, 0.25, 7000, 13)


def paper():
    parts = []
    for i, s in enumerate((0.0, 0.09, 0.2, 0.27)):
        d = 0.09 + 0.03 * (i % 2)
        parts.append((s, bp(noise(d), 1800, 8000) * asr(d, 0.02, 0.05) * (0.5 + RNG.random()), 0.7))
    return mixdown(parts)


def tape_click():
    motor = lp(saw(48, 0.7), 500) * asr(0.7, 0.1, 0.2) * 0.25 + bp(noise(0.7), 3000, 9000) * asr(0.7, 0.05, 0.2) * 0.15
    clunk = mixdown([(0, click(0.02, 900, 5000), 1), (0, thump(220, 100, 0.12, 0.03), 0.8)])
    return mixdown([(0, clunk, 1.0), (0.08, motor, 0.8)])


def radio(on=True):
    hiss = bp(noise(0.35), 500, 3200) * asr(0.35, 0.01, 0.1) * (1 + 0.6 * np.sign(sine(31, 0.35)))
    chirp = sine(np.linspace(1400, 2100, n_of(0.08)), 0.08) * asr(0.08, 0.005, 0.02)
    if on:
        return mixdown([(0, click(), 1.0), (0.02, hiss, 0.7), (0.05, chirp, 0.25)])
    return mixdown([(0, hiss[: n_of(0.18)], 0.6), (0.17, click(), 1.0), (0.17, beep(1050, 0.05), 0.25)])


def static_bed(dur):
    x = bp(noise(dur), 600, 4200) * (0.7 + 0.3 * lp(noise(dur), 9) * 8)
    return x + sparks(dur, 24) * 0.6


def flashlight_click():
    return mixdown([(0, click(0.012, 2500, 9000), 1.0), (0.03, click(0.01, 1500, 6000), 0.5)])


def locker(closing=False):
    clank = mixdown([(0, thump(240, 120, 0.14, 0.035), 0.9), (0, ring([276, 653, 1117, 1790], 0.5, 0.1), 0.45),
                     (0, click(0.02, 900, 6000), 0.6)])
    squeak = creak(0.4, 520, 700 if not closing else 380, 1.5)
    if closing:
        return reverb(mixdown([(0, squeak[: n_of(0.25)], 0.3), (0.22, clank, 1.0)]), 0.9, 0.25, 4200, 14)
    return reverb(mixdown([(0, click(0.02, 1200, 5000), 0.7), (0.05, squeak, 0.35), (0.36, clank, 0.35)]), 0.9, 0.25,
                  4200, 14)


def heartbeat():
    lub = thump(78, 42, 0.22, 0.06)
    dub = thump(96, 52, 0.18, 0.045)
    return lp(mixdown([(0, lub, 1.0), (0.27, dub, 0.7)], 0.8), 260)


def knock():
    hit = mixdown([(0, thump(150, 74, 0.3, 0.07), 1.0), (0, ring([171, 338, 596, 934], 0.45, 0.08), 0.55),
                   (0, click(0.014, 700, 3500), 0.5)])
    return reverb(hit, 2.4, 0.42, 2600, 15)


def creature_breath():
    def breath(dur, lo, hi):
        return bp(noise(dur), lo, hi) * asr(dur, dur * 0.45, dur * 0.45)

    growl = lp(saw(47 + 5 * lp(noise(2.6), 4) * 8, 2.6), 320) * (0.5 + 0.5 * sine(17, 2.6)) * asr(2.6, 0.6, 0.8)
    x = mixdown([(0, breath(1.1, 260, 1500), 1.0), (1.35, breath(1.25, 180, 900), 0.9), (0, growl, 0.22)])
    return reverb(x, 1.8, 0.3, 3000, 16)


def creature_click():
    parts = []
    s = 0.0
    for i in range(11):
        f = 640 + RNG.random() * 700
        parts.append((s, (click(0.012, 800, 5000) + pad_to(ring([f], 0.012, 0.006), n_of(0.012))), 0.5 + RNG.random()))
        s += 0.075 * (0.92 ** i) + RNG.random() * 0.012
    return reverb(mixdown(parts), 1.5, 0.35, 5000, 17)


def creature_screech():
    dur = 1.5
    f = np.concatenate([np.linspace(520, 1480, n_of(0.3)), np.linspace(1480, 610, n_of(1.2))])
    f = pad_to(f, n_of(dur))
    f[-1] = 610
    mod = sine(73, dur) * (180 + 120 * lp(noise(dur), 20) * 6)
    x = saw(f + mod, dur) * 0.5 + saw(f * 1.414 + mod, dur) * 0.3 + bp(noise(dur), 1500, 6000) * 0.7
    x = np.tanh(bp(x, 350, 7000) * 2.2) * asr(dur, 0.04, 0.7)
    return reverb(x, 2.4, 0.4, 5000, 18)


def creature_step(i):
    x = mixdown([(0, thump(92 - i * 6, 34, 0.45, 0.13), 1.0), (0.005, lp(noise(0.2), 700) * ad(0.2, 0.002, 0.04), 0.5),
                 (0.03, ring([2400 + i * 310, 3620 + i * 140], 0.5, 0.12), 0.07)])
    return reverb(x, 1.8, 0.35, 3000, 19)


def bell_tone(f, dur=2.0, decay=0.7):
    out = np.zeros(n_of(dur))
    for ratio, amp, dk in ((1.0, 1.0, 1.0), (2.76, 0.42, 0.6), (5.4, 0.2, 0.35), (8.93, 0.08, 0.2)):
        if f * ratio < SR * 0.45:
            out += sine(f * ratio, dur, RNG.random()) * ad(dur, 0.002, decay * dk) * amp
    return out


def crystal_chime():
    x = mixdown([(0, bell_tone(1318.5, 2.2), 0.7), (0.07, bell_tone(1975.5, 2.0), 0.4),
                 (0.16, bell_tone(1661.2, 1.9), 0.35)])
    return reverb(x, 3.0, 0.45, 9000, 20)


def glass_crack():
    parts = [(0, bp(noise(0.08), 2500, 11000) * ad(0.08, 0.0005, 0.018), 1.0)]
    for _ in range(26):
        s = RNG.random() ** 2 * 0.55
        parts.append((s, ring([2200 + RNG.random() * 5200], 0.09, 0.018), 0.12 + RNG.random() * 0.2))
    return reverb(mixdown(parts), 1.1, 0.3, 9000, 21)


def steam_hiss():
    return hp(noise(1.6), 2600) * asr(1.6, 0.03, 1.2)


def drip(i):
    f = np.linspace(520 + i * 190, 1500 + i * 260, n_of(0.06))
    x = sine(f, 0.06) * ad(0.06, 0.002, 0.014)
    return reverb(pad_to(x, n_of(0.12)), 2.0, 0.55, 5200, 22 + i)


def rumble():
    x = lp(noise(2.6), 90, 4) * 9 + sine(33 + 3 * lp(noise(2.6), 3) * 8, 2.6) * 0.7
    return x * asr(2.6, 0.5, 1.4)


def furnace():
    roar = lp(noise(4.0), 520) * 3 + bp(noise(4.0), 500, 2500) * 0.5
    swell = np.clip(tt(4.0) / 1.2, 0, 1) * asr(4.0, 0.1, 1.2)
    return reverb((roar + sparks(4.0, 90) * 0.7) * swell, 1.5, 0.25, 3000, 25)


def stinger(hard=False):
    dur = 2.6
    cluster = [146.8, 155.6, 207.7, 293.7, 311.1] if not hard else [103.8, 110.0, 207.7, 220.0, 415.3, 587.3]
    x = np.zeros(n_of(dur))
    for f in cluster:
        x += saw(f * (1 + 0.004 * RNG.random() + 0.006 * sine(4.3, dur, RNG.random())), dur)
    x = lp(x, 1800 if not hard else 3600) * asr(dur, 0.9 if not hard else 0.01, 1.3)
    parts = [(0, x, 0.25)]
    if hard:
        parts += [(0, thump(130, 30, 1.2, 0.35), 1.4), (0, creature_screech()[: n_of(1.0)], 0.3),
                  (0, bp(noise(0.3), 300, 5000) * ad(0.3, 0.001, 0.06), 0.8)]
    return reverb(mixdown(parts), 2.8, 0.4, 3600, 26)


def ui_blip(f0, f1, dur=0.07):
    return sine(np.linspace(f0, f1, n_of(dur)), dur) * asr(dur, 0.004, dur * 0.6)


# -------------------------------------------------------------------- voice
VOWELS = {"a": ((730, 90), (1090, 110), (2440, 170)), "e": ((530, 80), (1840, 130), (2480, 170)),
          "i": ((300, 70), (2200, 140), (2950, 190)), "o": ((570, 80), (840, 100), (2410, 170)),
          "u": ((320, 70), (870, 100), (2240, 170))}


def voiced(f0, dur, vowel, scale=1.0, breath=0.06):
    jitter = 1.0 + 0.012 * lp(noise(dur), 30) * 6
    src = saw(f0 * jitter, dur)
    src = lp(src, 3200, 1) + noise(dur) * breath
    out = np.zeros(n_of(dur))
    for (f, bw), g in zip(VOWELS[vowel], (1.0, 0.55, 0.25)):
        out += peak(src, f * scale, bw * scale) * g
    return out


def murmur(f0, scale, syllables, seed, rate=1.0, breath=0.06, muffle=3400.0):
    rng = np.random.default_rng(seed)
    parts = []
    s = 0.0
    pitch = 1.08
    for i in range(syllables):
        d = (0.09 + rng.random() * 0.11) / rate
        vowel = "aeiou"[rng.integers(0, 5)]
        p0 = f0 * pitch * (1 + (rng.random() - 0.5) * 0.16)
        p1 = f0 * pitch * (1 + (rng.random() - 0.55) * 0.18)
        contour = np.linspace(p0, p1, n_of(d))
        syl = voiced(contour, d, vowel, scale, breath) * asr(d, 0.025, 0.055)
        if rng.random() < 0.55:
            syl = mixdown([(0, bp(noise(0.035), 1800, 6000) * asr(0.035, 0.005, 0.02), 0.05), (0.02, syl, 1.0)])
        parts.append((s, syl, 0.7 + rng.random() * 0.5))
        s += d * 0.95 + (0.11 / rate if rng.random() < 0.18 else 0.012)
        pitch *= 0.975
    return lp(mixdown(parts), muffle)


VOICES = {
    "elias": (122, 1.0, 1.0, 0.06, 3400), "victor": (92, 0.94, 0.82, 0.14, 2600),
    "jonah": (112, 0.98, 1.05, 0.05, 3400), "okafor": (196, 1.14, 1.12, 0.05, 3800),
    "petra": (214, 1.17, 1.0, 0.07, 3800), "sayle": (104, 0.97, 0.86, 0.04, 3000),
    "ortiz": (128, 1.02, 1.18, 0.07, 3200), "clara": (228, 1.18, 0.9, 0.09, 3800),
    "child": (312, 1.38, 1.08, 0.08, 4600), "eli": (296, 1.36, 0.78, 0.2, 3000),
}


def make_voices():
    for name, (f0, scale, rate, breath, muffle) in VOICES.items():
        for i in range(3):
            x = murmur(f0, scale, 5 + i * 2, 100 + i + len(name) * 17, rate, breath, muffle)
            if name == "victor":
                x = np.tanh(bp(x, 220, 2600) / (np.max(np.abs(x)) + 1e-9) * 1.8)
            elif name == "eli":
                y = murmur(f0 * 1.012, scale, 5 + i * 2, 100 + i + len(name) * 17, rate, 0.3, muffle)
                n = max(len(x), len(y))
                x = pad_to(x, n) + pad_to(y, n) * 0.6
                x = reverb(x, 2.2, 0.45, 5000, 30)
            else:
                x = reverb(x, 0.5, 0.14, 4000, 31)
            write(f"voice/{name}_{i + 1}", x, 0.7, q=3)


# -------------------------------------------------------------------- music
def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# "The Seventh Morning": (midi note, beats) in three-four time, six lines of four bars
LULLABY = [
    [(76, 1), (74, 1), (72, 1), (74, 2), (71, 1), (72, 1), (71, 1), (69, 1), (71, 3)],
    [(72, 1), (71, 1), (69, 1), (71, 1), (67, 1), (67, 1), (69, 1), (72, 1), (71, 1), (69, 3)],
    [(76, 1), (74, 1), (72, 1), (74, 1), (76, 1), (74, 1), (77, 1), (76, 1), (74, 1), (76, 3)],
    [(72, 1), (74, 1), (76, 1), (74, 1), (72, 1), (69, 1), (72, 1), (71, 1), (67, 1), (69, 3)],
    [(67, 1), (69, 1), (72, 1), (76, 2), (74, 1), (72, 1), (74, 1), (76, 1), (79, 3)],
    [(77, 1), (76, 1), (74, 1), (76, 1), (72, 1), (69, 1), (72, 1), (74, 1), (71, 1), (72, 3)],
]
CHORDS = {"Am": (45, (57, 60, 64)), "G": (43, (55, 59, 62)), "Em": (40, (55, 59, 64)), "F": (41, (57, 60, 65)),
          "C": (48, (55, 60, 64)), "Dm": (50, (57, 62, 65)), "E": (40, (56, 59, 64))}
HARMONY = [["Am", "G", "Am", "Em"], ["Am", "Em", "F", "Am"], ["C", "G", "Dm", "E"], ["Am", "F", "G", "Am"],
           ["C", "C", "Am", "G"], ["Dm", "Am", "G", "C"]]


def box_note(f, dur=1.6, decay=0.75, bright=1.0):
    out = np.zeros(n_of(dur))
    for ratio, amp, dk in ((1, 1.0, 1.0), (2.0, 0.28, 0.55), (3.01, 0.12, 0.35), (4.18, 0.07 * bright, 0.2),
                           (6.8, 0.035 * bright, 0.12)):
        if f * ratio < SR * 0.45:
            out += sine(f * ratio * (1 + 0.0008 * RNG.standard_normal()), dur) * ad(dur, 0.003, decay * dk) * amp
    return out


def pad_note(f, dur, attack=0.7, release=0.9, cutoff=1100.0):
    out = np.zeros(n_of(dur))
    for det in (-0.0045, 0.0, 0.0052):
        out += saw(f * (1 + det) * (1 + 0.0018 * sine(4.6, dur, RNG.random())), dur)
    return lp(out, cutoff, 2) * asr(dur, attack, release) / 3


def lullaby_parts(beat, lines, start=0.0, octave=0, gain=1.0, accompany=True, decay=0.75):
    parts = []
    s = start
    for li in lines:
        line_start = s
        for m, b in LULLABY[li]:
            parts.append((s, box_note(hz(m + octave), min(3.2, b * beat + 1.0), decay * (0.8 + 0.3 * b)),
                          gain * (1.0 if b > 1 else 0.85)))
            s += b * beat
        if accompany:
            for bar, ch in enumerate(HARMONY[li]):
                root, tones = CHORDS[ch]
                t0 = line_start + bar * 3 * beat
                parts.append((t0, box_note(hz(root + 12 + octave), 2.2, 1.0, 0.4), gain * 0.42))
                parts.append((t0 + beat, box_note(hz(tones[1] + octave), 1.2, 0.45, 0.5), gain * 0.18))
                parts.append((t0 + 2 * beat, box_note(hz(tones[2] + octave), 1.2, 0.45, 0.5), gain * 0.16))
        s = line_start + 12 * beat
    return parts, s


def chords_pad(beat, lines, start=0.0, gain=0.2, cutoff=900.0):
    parts = []
    s = start
    for li in lines:
        for bar, ch in enumerate(HARMONY[li]):
            root, tones = CHORDS[ch]
            t0 = s + bar * 3 * beat
            for m in (root,) + tones:
                parts.append((t0, pad_note(hz(m), 3 * beat + 0.8, 0.8, 0.9, cutoff), gain))
        s += 12 * beat
    return parts


def sing(beat, lines, octave=0, scale=1.18, breath=0.05, vib=0.018, seed=5):
    """A wordless voice following the melody."""
    freq, amp = [], []
    prev = None
    for li in lines:
        total = 0
        for m, b in LULLABY[li]:
            n = n_of(b * beat)
            f = hz(m + octave)
            seg = np.full(n, f)
            if prev is not None:
                g = min(n, n_of(0.07))
                seg[:g] = np.linspace(prev, f, g)
            t = np.arange(n) / SR
            seg *= 1 + vib * np.clip((t - 0.22) / 0.3, 0, 1) * np.sin(2 * np.pi * 5.4 * t)
            freq.append(seg)
            e = np.clip(t / 0.09, 0, 1) * np.clip((b * beat - t) / 0.12, 0, 1) * 0.55 + 0.45
            amp.append(e)
            prev = f
            total += b
        rest = n_of((12 - total) * beat) if total < 12 else 0
        if rest:
            freq.append(np.full(rest, prev))
            amp.append(np.zeros(rest))
        amp[-1][-n_of(0.18):] *= np.linspace(1, 0, n_of(0.18))
    f = np.concatenate(freq)
    a = np.concatenate(amp)
    dur = len(f) / SR
    f = pad_to(f, n_of(dur))
    a = pad_to(a, n_of(dur))
    rng = np.random.default_rng(seed)
    jitter = 1.0 + 0.004 * lp(rng.standard_normal(len(f)), 24) * 6
    src = lp(saw(f * jitter, dur), 2600, 1) + noise(dur) * breath
    out = np.zeros(len(f))
    for (fc, bw), g in zip(((620, 90), (950, 110), (2700, 200)), (1.0, 0.45, 0.12)):
        out += peak(src, fc * scale, bw * scale) * g
    return lp(out, 4200) * a


def wow_flutter(x, depth=0.0028, rate=0.9):
    n = len(x)
    t = np.arange(n) / SR
    offset = depth * SR * (np.sin(2 * np.pi * rate * t) + 0.35 * np.sin(2 * np.pi * 7.3 * t) * 0.3) / (2 * np.pi * rate)
    return np.interp(np.arange(n) + offset, np.arange(n), x)


def wind(dur, seed=40):
    rng = np.random.default_rng(seed)
    base = rng.standard_normal(n_of(dur))
    low = lp(base, 420, 2)
    mid = bp(base, 500, 1100, 2)
    high = bp(base, 1400, 2600, 2)
    lfo = lambda f: np.clip(0.5 + lp(rng.standard_normal(n_of(dur)), f) * 40, 0.05, 1.4)
    return low * lfo(0.3) * 0.9 + mid * lfo(0.45) * 0.45 + high * lfo(0.6) * 0.12


def music_menu():
    beat = 60 / 86
    parts, end = lullaby_parts(beat, range(6), 1.0, 0, 0.8)
    x = mixdown(parts + [(0, wind(end + 2.0), 0.05)], end + 3.0)
    write("music/menu", loopify(stereo(x, 3.2, 0.42, 5200, 50), end, 2.0), 0.6, q=3, loop=True)


def music_tension():
    dur = 28.0
    parts = [(0, pad_note(hz(38), dur + 2, 3, 3, 320), 0.9), (0, pad_note(hz(39), dur + 2, 8, 6, 280), 0.45),
             (0, sine(hz(26), dur + 2) * 0.5, 0.5)]
    for k in range(int(dur / 1.75)):
        parts.append((k * 1.75, thump(64, 40, 0.3, 0.07), 0.5))
        parts.append((k * 1.75 + 0.32, thump(70, 44, 0.24, 0.05), 0.3))
    for t0, m, d in ((4.0, 86, 6.0), (13.0, 87, 5.0), (20.5, 80, 6.5)):
        x = sine(hz(m) * (1 + 0.01 * sine(5.1, d)), d) * asr(d, d * 0.6, d * 0.35)
        parts.append((t0, x, 0.07))
    x = mixdown(parts, dur + 2)
    write("music/tension", loopify(stereo(x, 2.8, 0.35, 3000, 52), dur, 2.0), 0.55, q=3, loop=True)


def music_chase():
    beat = 60 / 156
    bars = 8
    dur = bars * 4 * beat
    parts = []
    for i in range(int(bars * 4) + 4):
        t0 = i * beat
        parts.append((t0, thump(120, 42, 0.28, 0.09), 1.1))
        if i % 2 == 1:
            parts.append((t0, bp(noise(0.16), 900, 5200) * ad(0.16, 0.001, 0.04), 0.55))
        parts.append((t0 + beat / 2, thump(200, 90, 0.12, 0.03), 0.4))
    for i in range(int(bars * 8) + 8):
        m = (50, 50, 51, 50, 56, 50, 51, 49)[i % 8]
        x = lp(saw(hz(m), beat / 2) + saw(hz(m + 12) * 1.004, beat / 2), 1700) * asr(beat / 2, 0.006, 0.06)
        parts.append((i * beat / 2, x, 0.32))
    for k in range(4):
        d = 2 * 4 * beat
        x = saw(np.linspace(hz(74 + k), hz(77 + k), n_of(d)), d) + saw(np.linspace(hz(75 + k), hz(78 + k), n_of(d)), d)
        parts.append((k * d, lp(x, 2600) * np.linspace(0, 1, n_of(d)) ** 2, 0.14))
    x = mixdown(parts, dur + 1.0)
    write("music/chase", loopify(stereo(x, 0.9, 0.16, 4000, 54), dur, 0.25), 0.68, q=3, loop=True)


def music_lullaby_tape():
    beat = 60 / 78
    voice = sing(beat, range(6), -2, 1.18, 0.07, 0.016)
    dur = len(voice) / SR + 3.0
    hiss = bp(noise(dur), 1500, 9000) * 0.05 + lp(noise(dur), 180) * 0.12 + sparks(dur, 5) * 0.12
    x = mixdown([(1.2, voice, 0.75), (0, hiss, 0.5), (0, tape_click(), 0.8), (dur - 1.0, tape_click(), 0.6)], dur)
    x = bp(wow_flutter(x), 180, 5200)
    write("music/lullaby_tape", np.tanh(norm(x, 1.0) * 1.3), 0.7, q=3)


def music_deep_theme():
    dur = 44.0
    parts = [(0, pad_note(hz(33), dur + 3, 4, 4, 380), 0.7), (0, pad_note(hz(40), dur + 3, 6, 5, 520), 0.45)]
    scale = [69, 72, 74, 76, 79, 81, 84]
    rng = np.random.default_rng(60)
    t0 = 0.8
    while t0 < dur - 1:
        parts.append((t0, bell_tone(hz(int(rng.choice(scale)) + 12), 2.6, 0.9), 0.07 + rng.random() * 0.07))
        t0 += 0.6 + rng.random() * 2.1
    for start, li in ((6.0, 0), (25.0, 4)):
        t = start
        for m, b in LULLABY[li]:
            parts.append((t, bell_tone(hz(m - 12), 3.2, 1.3), 0.14))
            t += b * 1.15
    for start, root in ((0, 57), (11, 53), (22, 55), (33, 57)):
        for m in (root, root + 7, root + 12, root + 15):
            parts.append((start, pad_note(hz(m), 13.0, 4.0, 4.5, 1000), 0.1))
    x = mixdown(parts, dur + 3)
    write("music/deep_theme", loopify(stereo(x, 4.0, 0.45, 6000, 56), dur, 3.0), 0.62, q=3, loop=True)


def music_ending_found():
    beat = 60 / 80
    parts, end = lullaby_parts(beat, range(6), 0.6, 0, 0.8)
    parts += chords_pad(beat, range(6), 0.6, 0.11, 1400)
    voice = sing(beat, range(6), -12, 1.0, 0.04, 0.014)
    parts.append((0.6, voice, 0.2))
    for m in (48, 55, 60, 64, 72):
        parts.append((end, pad_note(hz(m), 7.0, 1.0, 4.0, 1500), 0.16))
    parts += [(end + 0.4 + i * 0.22, box_note(hz(m), 3.0, 1.4), 0.5) for i, m in enumerate((72, 76, 79, 84))]
    x = mixdown(parts, end + 8.0)
    write("music/ending_found", stereo(x, 3.4, 0.4, 6000, 58), 0.7, q=3)


def music_ending_sealed():
    beat = 60 / 58
    parts, end = lullaby_parts(beat, (0, 1), 1.0, -12, 0.75, False, 1.5)
    parts += [(1.0, pad_note(hz(45), 14.0, 3, 4, 600), 0.3), (13.0, pad_note(hz(40), 14.0, 3, 4, 500), 0.3),
              (13.0, pad_note(hz(46), 14.0, 6, 6, 400), 0.14)]
    for i, t0 in enumerate((end + 0.5, end + 1.6, end + 2.7)):
        parts.append((t0, knock(), 0.5 + i * 0.1))
    x = mixdown(parts, end + 7.0)
    write("music/ending_sealed", stereo(x, 3.6, 0.42, 3800, 60), 0.7, q=3)


def music_ending_stay():
    beat = 60 / 62
    parts, end = lullaby_parts(beat, (4, 5), 2.0, -12, 0.5, False, 1.6)
    parts.append((0, pad_note(hz(36), end + 8, 4, 6, 420), 0.5))
    parts.append((2.0, pad_note(hz(55), end + 4, 5, 6, 700), 0.16))
    hum = sing(beat, (4, 5), 0, 1.36, 0.14, 0.01, 9)
    parts.append((2.0 + beat * 3, hum, 0.09))
    x = mixdown(parts, end + 9.0)
    write("music/ending_stay", stereo(x, 4.0, 0.46, 4600, 62), 0.65, q=3)


# ----------------------------------------------------------------- ambience
def amb_exterior():
    dur = 24.0
    x = wind(dur + 2, 70) + wind(dur + 2, 71) * 0.4
    write("ambience/exterior", loopify(stereo(x, 1.5, 0.2, 3500, 64), dur, 2.0), 0.55, q=3, loop=True)


def hum_bed(dur, base, level=1.0):
    x = sine(base, dur) * 0.4 + sine(base * 2.003, dur) * 0.16 + sine(base * 3.01, dur) * 0.06
    return (x + lp(noise(dur), 160) * 2.4) * level


def amb_facility():
    dur = 30.0
    parts = [(0, hum_bed(dur + 2, 49.0, 0.45), 1.0), (0, bp(noise(dur + 2), 300, 900) * 0.07, 1.0)]
    for t0, gain in ((3.0, 0.16), (11.5, 0.1), (19.0, 0.2), (26.0, 0.09)):
        parts.append((t0, reverb(creak(1.4, 120, 80, 2.0), 3.0, 0.7, 1800, 65), gain))
    for t0 in (7.0, 23.0):
        parts.append((t0, reverb(thump(90, 40, 0.6, 0.15), 3.4, 0.8, 1200, 66), 0.5))
    x = mixdown(parts, dur + 2)
    write("ambience/facility", loopify(stereo(x, 2.6, 0.3, 2600, 66), dur, 2.0), 0.45, q=3, loop=True)


def amb_medical():
    dur = 24.0
    parts = [(0, hum_bed(dur + 2, 60.0, 0.3), 1.0), (0, sine(1970, dur + 2) * (0.5 + 0.5 * sine(0.25, dur + 2)), 0.006)]
    for t0 in (4.0, 9.5, 17.0):
        parts.append((t0, drip(1), 0.3))
    parts.append((13.0, reverb(creak(0.9, 700, 520), 2.6, 0.6, 3000, 67), 0.06))
    x = mixdown(parts, dur + 2)
    write("ambience/medical", loopify(stereo(x, 2.4, 0.3, 3600, 68), dur, 2.0), 0.4, q=3, loop=True)


def amb_tunnels():
    dur = 24.0
    parts = [(0, hum_bed(dur + 2, 41.0, 0.7), 1.0), (0, hp(noise(dur + 2), 3200) * (0.04 + 0.03 * sine(0.17, dur + 2)),
                                                    1.0)]
    rng = np.random.default_rng(72)
    t0 = 0.5
    while t0 < dur:
        parts.append((t0, drip(int(rng.integers(0, 3))), 0.14 + rng.random() * 0.3))
        t0 += 0.7 + rng.random() * 2.2
    for t0 in (6.0, 18.5):
        parts.append((t0, reverb(ring([143, 371, 590], 1.2, 0.3), 3.0, 0.6, 2400, 69), 0.3))
    x = mixdown(parts, dur + 2)
    write("ambience/tunnels", loopify(stereo(x, 2.0, 0.3, 3000, 70), dur, 2.0), 0.5, q=3, loop=True)


def amb_power():
    dur = 16.0
    x = engine(dur + 1, 13.0) * 0.4 + hum_bed(dur + 1, 50.0, 0.8) + hum_bed(dur + 1, 100.5, 0.2)
    write("ambience/power", loopify(stereo(lp(x, 1800), 1.2, 0.2, 2200, 72), dur, 1.0), 0.5, q=3, loop=True)


def amb_deep():
    dur = 32.0
    parts = [(0, hum_bed(dur + 3, 36.0, 0.5), 1.0)]
    for f, rate, g in ((220.0, 0.07, 0.05), (329.6, 0.11, 0.035), (493.9, 0.05, 0.025), (659.3, 0.13, 0.015)):
        parts.append((0, sine(f * (1 + 0.003 * sine(3.1, dur + 3)), dur + 3) * (0.5 + 0.5 * sine(rate, dur + 3)), g * 4))
    rng = np.random.default_rng(74)
    t0 = 1.0
    while t0 < dur:
        parts.append((t0, bell_tone(float(rng.choice([880, 1174.7, 1318.5, 1760])), 3.0, 1.1), 0.025 + rng.random() * 0.04))
        t0 += 1.2 + rng.random() * 3.0
    x = mixdown(parts, dur + 3)
    write("ambience/deep", loopify(stereo(x, 4.0, 0.5, 6000, 74), dur, 3.0), 0.45, q=3, loop=True)


# -------------------------------------------------------------------- build
def make_sfx():
    for i in range(4):
        write(f"sfx/step_concrete_{i + 1}", step_concrete(i), 0.6)
        write(f"sfx/step_metal_{i + 1}", step_metal(i), 0.6)
        write(f"sfx/step_snow_{i + 1}", step_snow(i), 0.55)
        write(f"sfx/step_wood_{i + 1}", step_wood(i), 0.6)
        write(f"sfx/step_rock_{i + 1}", step_rock(i), 0.6)
    for i in range(3):
        write(f"sfx/creature_step_{i + 1}", creature_step(i), 0.85)
        write(f"sfx/drip_{i + 1}", drip(i), 0.6)
    simple = {
        "door_open": (door(), 0.8), "door_close": (door(True), 0.85), "door_locked": (door_locked(), 0.7),
        "keypad_beep": (beep(1046), 0.5), "keypad_ok": (keypad_ok(), 0.55), "keypad_fail": (keypad_fail(), 0.55),
        "breaker": (breaker(), 0.8), "breaker_trip": (breaker_trip(), 0.95), "generator_start": (generator_start(), 0.85),
        "pickup": (pickup(), 0.55), "paper": (paper(), 0.6), "tape_click": (tape_click(), 0.6),
        "radio_on": (radio(True), 0.55), "radio_off": (radio(False), 0.55), "flashlight_click": (flashlight_click(), 0.6),
        "locker_open": (locker(), 0.7), "locker_close": (locker(True), 0.75), "heartbeat": (heartbeat(), 0.9),
        "knock": (knock(), 0.9), "creature_breath": (creature_breath(), 0.75), "creature_click": (creature_click(), 0.7),
        "creature_screech": (creature_screech(), 0.85), "crystal_chime": (crystal_chime(), 0.55),
        "glass_crack": (glass_crack(), 0.7), "steam_hiss": (steam_hiss(), 0.5), "rumble": (rumble(), 0.85),
        "furnace": (furnace(), 0.85), "stinger_soft": (stinger(), 0.6), "stinger_hard": (stinger(True), 0.9),
        "ui_move": (ui_blip(620, 660, 0.05), 0.3), "ui_select": (ui_blip(660, 990, 0.09), 0.4),
        "ui_back": (ui_blip(660, 440, 0.09), 0.4),
    }
    for name, (x, level) in simple.items():
        write(f"sfx/{name}", x, level)
    write("sfx/static_loop", loopify(static_bed(4.5), 4.0, 0.4), 0.45, loop=True)
    write("sfx/generator_loop", loopify(engine(5.0, 14.0), 4.0, 0.5), 0.7, loop=True)
    hum = sing(60 / 70, (0, 1), 0, 1.36, 0.16, 0.008, 21)
    write("sfx/hum_child", reverb(hum, 2.8, 0.5, 3600, 76), 0.6, q=3)


def main():
    make_sfx()
    make_voices()
    for fn in (amb_exterior, amb_facility, amb_medical, amb_tunnels, amb_power, amb_deep):
        fn()
    for fn in (music_menu, music_tension, music_chase, music_lullaby_tape, music_deep_theme, music_ending_found,
               music_ending_sealed, music_ending_stay):
        fn()
    total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs)
    print(f"audio done, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
