"""Original audio: 2-operator FM synthesis, noise percussion, formant voices."""
import io, struct, subprocess, wave
import numpy as np

SR = 32000


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def env(n, a=0.005, d=0.1, s=0.0, r=0.05):
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    rn = min(n, int(r * SR))
    if rn:
        e[-rn:] *= np.linspace(1, 0, rn)
    return e


def fm(freq, dur, ratio=1.0, index=2.0, a=0.005, d=0.2, s=0.3, mod_d=0.15, vib=0.0):
    t = t_(dur)
    f = freq * (1 + vib * np.sin(2 * np.pi * 5.2 * t) * np.clip(t * 3, 0, 1))
    ph = 2 * np.pi * np.cumsum(f) / SR
    mod = np.sin(ph * ratio) * index * (0.25 + 0.75 * np.exp(-t / mod_d))
    return np.sin(ph + mod) * env(len(t), a, d, s)


def noise(dur, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, int(dur * SR))


def bandpass(x, lo, hi):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    gain = 1 / (1 + (lo / np.maximum(fr, 1)) ** 4) / (1 + (fr / hi) ** 4)
    return np.fft.irfft(f * gain, len(x))


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def crush(x, bits=8):
    q = 2 ** (bits - 1)
    return np.round(x * q) / q


def pcm(x, rate=SR):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return b.getvalue()


# -- sound effects -----------------------------------------------------------
def swing(heavy=False, seed=1):
    dur = 0.22 if heavy else 0.14
    x = bandpass(noise(dur, seed), 300 if heavy else 900, 2200 if heavy else 5000)
    t = t_(dur)
    return norm(x * np.sin(np.pi * t / dur) ** 2, 0.45)


def impact(heavy=False, seed=2):
    dur = 0.28 if heavy else 0.16
    t = t_(dur)
    thump = np.sin(2 * np.pi * np.cumsum(150 * np.exp(-t / 0.05) + 45) / SR) * np.exp(-t / 0.08)
    crack = bandpass(noise(dur, seed), 500, 3500) * np.exp(-t / (0.05 if heavy else 0.025))
    return norm(crush(thump * (1.0 if heavy else 0.6) + crack * 1.5, 7), 0.9 if heavy else 0.7)


def block(seed=3):
    t = t_(0.14)
    return norm(crush(fm(520, 0.14, ratio=3.7, index=4, d=0.03, s=0) + bandpass(noise(0.14, seed), 1500, 6000) * np.exp(-t / 0.02), 7), 0.6)


def cast(pitch):
    t = t_(0.55)
    up = fm(pitch * 1.5, 0.55, ratio=2.01, index=5, a=0.04, d=0.4, s=0.2, mod_d=0.5, vib=0.04)
    sweep = np.sin(2 * np.pi * np.cumsum(pitch + pitch * 3 * t / 0.55) / SR) * np.exp(-t / 0.25)
    return norm(up + 0.5 * sweep, 0.7)


def drone():
    a = fm(55, 2.2, ratio=1.41, index=6, a=0.2, d=1.5, s=0.6, mod_d=1.5)
    b = fm(58.3, 2.2, ratio=0.5, index=3, a=0.4, d=1.5, s=0.6)
    return norm(a + b + 0.3 * bandpass(noise(2.2, 9), 80, 700) * env(len(a), 0.6, 1.0, 0.4, 0.4), 0.85)


def voice(pitch, kind, seed=0):
    """Synthesised grunt: a buzzy source shaped by vowel formants."""
    dur, f1, f2, bend = {"attack": (0.20, 750, 1200, -0.15), "hurt": (0.26, 500, 1700, -0.35),
                         "ko": (0.95, 700, 1100, -0.55)}[kind]
    t = t_(dur)
    f = pitch * (1 + bend * t / dur) * (1 + 0.02 * np.sin(2 * np.pi * 27 * t))
    ph = np.cumsum(f) / SR
    src = 2 * (ph % 1.0) - 1 + 0.25 * noise(dur, seed + 11)
    spec = np.fft.rfft(src)
    fr = np.fft.rfftfreq(len(src), 1 / SR)
    scale = 1.0 + (pitch - 180) / 900
    g = sum(amp * np.exp(-((fr - c * scale) / bw) ** 2) for c, bw, amp in
            ((f1, 130, 1.0), (f2, 180, 0.6), (2700, 300, 0.25))) + 0.03
    x = np.fft.irfft(spec * g, len(src))
    return norm(x * env(len(t), 0.015, dur * 0.7, 0.2, dur * 0.3), 0.75)


def write_snd(path, sounds):
    """sounds: list of (group, number, wav_bytes)."""
    head = bytearray(512)
    head[0:12] = b"ElecbyteSnd\0"
    struct.pack_into("<HHII", head, 12, 0, 4, len(sounds), 512)
    out = bytearray(head)
    for g, n, data in sounds:
        nxt = len(out) + 16 + len(data)
        out += struct.pack("<IIii", nxt, len(data), g, n) + data
    open(path, "wb").write(out)


def char_sounds(path, pitch, seed):
    s = [(0, 0, swing(False, seed)), (0, 1, swing(True, seed + 1)), (1, 0, impact(False, seed + 2)),
         (1, 1, impact(True, seed + 3)), (2, 0, block(seed + 4)), (3, 0, cast(pitch)),
         (4, 0, voice(pitch, "attack", seed)), (4, 1, voice(pitch, "hurt", seed)),
         (4, 2, voice(pitch, "ko", seed)), (5, 0, impact(False, seed + 7) * 0.4), (6, 0, drone())]
    write_snd(path, [(g, n, pcm(x)) for g, n, x in s])


# -- music -------------------------------------------------------------------
SCALES = {
    "hijaz": (0, 1, 4, 5, 7, 8, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "double": (0, 1, 4, 5, 7, 8, 11), "aeolian": (0, 2, 3, 5, 7, 8, 10),
    "hyper": (0, 2, 3, 6, 7, 9, 10), "lydian": (0, 2, 4, 6, 7, 9, 11),
}


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def song(path, seed, bpm=112, root=50, scale="hijaz", bars=16, style="ritual"):
    """Compose and render a looping track.  Deterministic for a given seed."""
    rng = np.random.default_rng(seed)
    sc = SCALES[scale]
    step = 60.0 / bpm / 4
    total = int(bars * 16 * step * SR)
    mix = np.zeros((total, 2))
    cache = {}

    def put(key, make, at, gain, pan=0.0):
        if key not in cache:
            cache[key] = make()
        x = cache[key]
        i = int(at * step * SR) % total
        for off in range(0, len(x), total - i if total > i else total):
            n = min(len(x) - off, total - i)
            mix[i:i + n, 0] += x[off:off + n] * gain * (1 - pan) / 2
            mix[i:i + n, 1] += x[off:off + n] * gain * (1 + pan) / 2
            i = 0

    def deg(d, octave=0):
        o, k = divmod(d, len(sc))
        return root + 12 * (o + octave) + sc[k]

    def kick():
        t = t_(0.18)
        return np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t / 0.04) + 42) / SR) * np.exp(-t / 0.09)

    def snare():
        t = t_(0.16)
        return bandpass(noise(0.16, seed), 900, 6000) * np.exp(-t / 0.045) * 2

    def tom(f):
        return lambda: fm(f, 0.22, ratio=1.59, index=2.5, d=0.08, s=0, mod_d=0.04)

    def hat():
        t = t_(0.05)
        return bandpass(noise(0.05, seed + 5), 6000, 14000) * np.exp(-t / 0.012)

    def anvil():
        return fm(410, 0.3, ratio=3.53, index=6, d=0.07, s=0, mod_d=0.2)

    patterns = {
        "ritual":     ([0, 6, 10], [4, 12], [3, 7, 11, 14, 15], 2),
        "industrial": ([0, 3, 8, 11], [4, 12], [6, 14], 1),
        "ambient":    ([0], [], [10, 14], 4),
        "march":      ([0, 4, 8, 12], [4, 12, 14, 15], [2, 10], 2),
    }
    kicks, snares, toms, hat_every = patterns[style]
    bass_riff = [0, 0, 0, 1, 0, 0, -2, -1]
    progression = [0, 0, 1, 0, 3, 1, 0, 6 - 7]
    motif = [int(v) for v in rng.choice([0, 1, 2, 3, 4, 5, 7], 8)]
    rhythm = [int(v) for v in rng.choice([2, 2, 3, 4], 8)]

    for bar in range(bars):
        base = bar * 16
        chord = progression[(bar // 2) % len(progression)]
        for k in kicks:
            put("kick", kick, base + k, 0.9)
        for k in snares:
            put("snare", snare, base + k, 0.35)
        for k in toms:
            f = 90 + 40 * (k % 3)
            put("tom%d" % f, tom(f), base + k, 0.45, pan=(k % 5 - 2) / 3)
        for k in range(0, 16, hat_every):
            put("hat", hat, base + k, 0.12 if k % 4 else 0.2, pan=0.4)
        if style == "industrial" and bar % 2:
            put("anvil", anvil, base + 10, 0.14, pan=-0.5)
        # bass
        for i, k in enumerate((0, 2, 4, 6, 8, 10, 12, 14) if style != "ambient" else (0,)):
            n = deg(chord + bass_riff[i], -1)
            dur = step * (1.8 if style != "ambient" else 15)
            put(("b", n, dur), lambda n=n, dur=dur: fm(midi(n), dur, ratio=1.0, index=2.8, d=0.18, s=0.35), base + k, 0.34)
        # pad
        if bar % 2 == 0:
            for j, iv in enumerate((0, 4)):
                n = deg(chord + iv, 0)
                put(("p", n), lambda n=n: fm(midi(n), step * 33, ratio=2.0, index=1.1, a=0.35, d=2.0, s=0.7,
                                             mod_d=2.0, vib=0.006), base, 0.11, pan=(-0.6, 0.6)[j])
        # melody: statement, answer, rest, variation
        phrase = bar % 4
        if bar >= 2 and phrase != 2:
            pos = 0
            for i in range(8):
                if pos >= 16:
                    break
                d = motif[(i + (phrase == 3) * 3) % 8] + chord - (phrase == 1) * 1
                if phrase == 3 and i > 4:
                    d = 7 - i + 4
                n = deg(d, 1)
                dur = step * rhythm[i] * 0.95
                lead = lambda n=n, dur=dur: fm(midi(n), dur, ratio=3.0 if style == "ambient" else 2.0,
                                               index=1.8, a=0.02, d=0.3, s=0.5, vib=0.012)
                put(("l", n, dur), lead, base + pos, 0.20, pan=-0.15)
                put(("l", n, dur), lead, base + pos + 3, 0.07, pan=0.7)  # echo
                pos += rhythm[i]
    mix = np.tanh(mix * 1.1)
    mix /= np.max(np.abs(mix)) * 1.15
    raw = (mix * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "3", "-fflags", "+bitexact", path], input=raw, check=True)
