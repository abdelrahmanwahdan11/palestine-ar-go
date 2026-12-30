#!/usr/bin/env python3
"""
Procedural Palestinian heritage audio synthesizer for Palestine AR Go (فلسطين جو).

Generates pure WAV files (22050 Hz, 16-bit mono — compact for mobile APK) using
only Python standard library modules:
  - heritage_ambient_hijaz.wav : Warm looping Eastern oud melody in Maqam Hijaz + drone + daf
  - sfx_discover.wav           : Sparkling discovery chime chord
  - sfx_throw.wav              : Soft wind/leaf whoosh for throwing the Olive Branch token
  - sfx_victory.wav            : Celebratory Hijaz cadence fanfare with daf double strike
  - sfx_ui_tap.wav             : Subtle warm wooden click for UI buttons
  - sfx_tts_fallback.wav       : Gentle musical chime cue when Android TTS is muted/unavailable
"""

import math
import os
import random
import struct
import wave

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
AUDIO_DIR = os.path.join(REPO_ROOT, "UnityProject", "Assets", "Audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

SR = 22050


def save_wav(filename: str, samples: list[float]):
    path = os.path.join(AUDIO_DIR, filename)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.88 / max(peak, 1e-6)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        frames = bytearray()
        for s in samples:
            val = max(-32767, min(32767, int(s * scale * 32767)))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(frames)
    print(f"[OK] Generated {path} ({len(samples)/SR:.2f}s, {os.path.getsize(path)/1024.0:.1f} KB)")


def synth_oud_note(freq: float, dur: float, amp: float = 0.65, rng: random.Random = None) -> list[float]:
    """Karplus-Strong plucked string synthesis with warm oud body filtering."""
    n = int(SR * dur)
    delay = max(2, int(SR / freq))
    if rng is None:
        rng = random.Random(42)
    buf = [(rng.random() * 2.0 - 1.0) * 0.65 for _ in range(delay)]
    # Slight low-pass on excitation for warm nylon-oud pluck
    for i in range(1, delay):
        buf[i] = 0.55 * buf[i] + 0.45 * buf[i - 1]
    out = [0.0] * n
    idx = 0
    for i in range(n):
        cur = buf[idx]
        nxt = buf[(idx + 1) % delay]
        buf[idx] = 0.992 * 0.5 * (cur + nxt)
        idx = (idx + 1) % delay
        env = min(1.0, i / (0.008 * SR)) * math.exp(-i / (SR * (dur * 0.72)))
        out[i] = (cur * 0.78 + 0.22 * math.sin(2.0 * math.pi * freq * i / SR)) * env * amp
    return out


def synth_daf_hit(dur: float, f0: float, f1: float, amp: float, noise_mix: float = 0.15, rng: random.Random = None) -> list[float]:
    n = int(SR * dur)
    if rng is None:
        rng = random.Random(101)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / SR
        f = f1 + (f0 - f1) * math.exp(-t * 26.0)
        phase += 2.0 * math.pi * f / SR
        env = math.exp(-t * (14.0 if f0 < 150 else 28.0))
        nz = (rng.random() * 2.0 - 1.0) * math.exp(-t * 45.0)
        out[i] = ((1.0 - noise_mix) * math.sin(phase) * env + noise_mix * nz) * amp
    return out


def mix_into(dest: list[float], src: list[float], start_sec: float):
    off = int(start_sec * SR)
    for i, s in enumerate(src):
        pos = off + i
        if 0 <= pos < len(dest):
            dest[pos] += s


def apply_gentle_reverb(samples: list[float], delay_ms: int = 85, feedback: float = 0.28) -> list[float]:
    d = int(SR * delay_ms / 1000.0)
    out = list(samples)
    for i in range(d, len(out)):
        out[i] += out[i - d] * feedback
    return out


def gen_ambient_hijaz():
    # D Hijaz: D3(146.83), Eb3(155.56), F#3(185.00), G3(196.00), A3(220.00), Bb3(233.08), C4(261.63), D4(293.66), Eb4(311.13), F#4(369.99)
    notes_hz = {
        "D3": 146.83, "Eb3": 155.56, "Fs3": 185.00, "G3": 196.00, "A3": 220.00, "Bb3": 233.08,
        "C4": 261.63, "D4": 293.66, "Eb4": 311.13, "Fs4": 369.99, "G4": 392.00, "A4": 440.00
    }
    bpm = 75.0
    beat = 60.0 / bpm  # 0.8s per beat
    total_beats = 20   # 16.0 seconds seamless loop
    total = int(total_beats * beat * SR)
    buf = [0.0] * total
    rng = random.Random(2026)

    # Warm breathing drone on D2 + A2 (very gentle)
    for i in range(total):
        t = i / SR
        swell = 0.65 + 0.35 * math.sin(2.0 * math.pi * t / (total_beats * beat))
        drone = (
            math.sin(2.0 * math.pi * 73.42 * t) * 0.14
            + math.sin(2.0 * math.pi * 110.00 * t) * 0.08
            + math.sin(2.0 * math.pi * 146.83 * t) * 0.05
        ) * swell
        buf[i] += drone

    # Soulful Maqam Hijaz oud phrase (beat_pos, note, dur_beats, amp)
    melody = [
        (0.0, "D4", 1.5, 0.55), (1.5, "Eb4", 0.5, 0.45), (2.0, "Fs4", 1.0, 0.62), (3.0, "G4", 1.0, 0.50),
        (4.0, "Fs4", 1.0, 0.56), (5.0, "Eb4", 1.0, 0.48), (6.0, "D4", 2.0, 0.60),
        (8.0, "A3", 1.0, 0.48), (9.0, "D4", 1.0, 0.54), (10.0, "Fs4", 1.0, 0.58), (11.0, "A4", 1.5, 0.52),
        (12.5, "G4", 0.5, 0.46), (13.0, "Fs4", 1.0, 0.55), (14.0, "Eb4", 1.0, 0.50),
        (15.0, "D4", 1.0, 0.52), (16.0, "C4", 0.5, 0.40), (16.5, "Bb3", 0.5, 0.42),
        (17.0, "A3", 1.0, 0.48), (18.0, "Fs3", 0.5, 0.44), (18.5, "G3", 0.5, 0.45), (19.0, "D3", 1.0, 0.56),
    ]
    for bpos, nname, db, amp in melody:
        mix_into(buf, synth_oud_note(notes_hz[nname], db * beat + 0.45, amp, rng), bpos * beat)

    # Gentle Maqsoum-inspired soft frame drum (daf) groove: Dum - Tek - - Dum - Tek -
    dum = synth_daf_hit(0.32, 92.0, 56.0, 0.26, 0.08, rng)
    tek = synth_daf_hit(0.14, 340.0, 190.0, 0.12, 0.42, rng)
    for bar in range(5):
        base = bar * 4.0 * beat
        mix_into(buf, dum, base)
        mix_into(buf, tek, base + 0.5 * beat)
        mix_into(buf, dum, base + 2.0 * beat)
        mix_into(buf, tek, base + 3.0 * beat)

    # Subtle fade in/out edges so loop clicks never happen
    fade = int(0.08 * SR)
    for i in range(fade):
        w = i / fade
        buf[i] *= w
        buf[-1 - i] *= w
    buf = apply_gentle_reverb(buf, 110, 0.22)
    save_wav("heritage_ambient_hijaz.wav", buf)


def gen_discover_sfx():
    dur = 1.35
    buf = [0.0] * int(SR * dur)
    rng = random.Random(7)
    # Warm ascending D major / Hijaz sparkle
    notes = [(0.00, 293.66, 0.55), (0.09, 369.99, 0.55), (0.18, 440.00, 0.60), (0.28, 587.33, 0.72), (0.42, 739.99, 0.62)]
    for t0, hz, amp in notes:
        n = int(SR * 0.85)
        ch = []
        for i in range(n):
            t = i / SR
            env = min(1.0, t / 0.01) * math.exp(-t * 3.6)
            val = (math.sin(2 * math.pi * hz * t) + 0.35 * math.sin(4 * math.pi * hz * t) + 0.15 * math.sin(6 * math.pi * hz * t)) * env * amp
            ch.append(val)
        mix_into(buf, ch, t0)
        mix_into(buf, synth_oud_note(hz, 0.7, amp * 0.35, rng), t0)
    buf = apply_gentle_reverb(buf, 75, 0.30)
    save_wav("sfx_discover.wav", buf)


def gen_throw_sfx():
    dur = 0.45
    n = int(SR * dur)
    buf = [0.0] * n
    rng = random.Random(99)
    # Band-swept air whoosh + soft metallic leaf twinkle
    lp = 0.0
    for i in range(n):
        t = i / dur / SR
        alpha = 0.06 + 0.36 * math.sin(t * math.pi)
        nz = rng.random() * 2.0 - 1.0
        lp = lp + alpha * (nz - lp)
        env = math.sin(t * math.pi) ** 1.3
        twinkle = math.sin(2 * math.pi * (520.0 + 480.0 * t) * (i / SR)) * env * 0.16
        buf[i] = lp * env * 1.6 + twinkle
    save_wav("sfx_throw.wav", buf)


def gen_victory_sfx():
    dur = 2.1
    buf = [0.0] * int(SR * dur)
    rng = random.Random(313)
    # Celebratory Hijaz cadence ending on glowing resonant D major-style bell
    phrase = [(0.00, 293.66, 0.45), (0.12, 369.99, 0.48), (0.24, 440.00, 0.52), (0.36, 466.16, 0.48), (0.48, 587.33, 0.68), (0.72, 739.99, 0.65), (0.72, 587.33, 0.55), (0.72, 440.00, 0.48)]
    for t0, hz, amp in phrase:
        mix_into(buf, synth_oud_note(hz, 1.15, amp, rng), t0)
        n = int(SR * 1.1)
        bell = [math.sin(2 * math.pi * hz * (i / SR)) * math.exp(-(i / SR) * 2.8) * amp * 0.42 for i in range(n)]
        mix_into(buf, bell, t0)
    mix_into(buf, synth_daf_hit(0.35, 105.0, 58.0, 0.45, 0.10, rng), 0.0)
    mix_into(buf, synth_daf_hit(0.30, 125.0, 65.0, 0.35, 0.15, rng), 0.60)
    mix_into(buf, synth_daf_hit(0.45, 96.0, 54.0, 0.52, 0.08, rng), 0.72)
    buf = apply_gentle_reverb(buf, 95, 0.32)
    save_wav("sfx_victory.wav", buf)


def gen_ui_tap_sfx():
    dur = 0.12
    n = int(SR * dur)
    buf = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 42.0)
        buf.append((math.sin(2 * math.pi * 620.0 * t) * 0.6 + math.sin(2 * math.pi * 980.0 * t) * 0.25) * env)
    save_wav("sfx_ui_tap.wav", buf)


def gen_tts_fallback_sfx():
    dur = 1.6
    buf = [0.0] * int(SR * dur)
    rng = random.Random(55)
    for t0, hz in [(0.0, 293.66), (0.28, 369.99), (0.56, 440.00), (0.88, 369.99)]:
        mix_into(buf, synth_oud_note(hz, 0.8, 0.48, rng), t0)
    buf = apply_gentle_reverb(buf, 90, 0.26)
    save_wav("sfx_tts_fallback.wav", buf)


def main():
    print("=== Palestine AR Go — Procedural Heritage Audio Generator ===")
    gen_ambient_hijaz()
    gen_discover_sfx()
    gen_throw_sfx()
    gen_victory_sfx()
    gen_ui_tap_sfx()
    gen_tts_fallback_sfx()
    print("=== ALL AUDIO FILES GENERATED SUCCESSFULLY ===")


if __name__ == "__main__":
    main()
