# SPDX-License-Identifier: GPL-3.0-or-later
"""Finds beats in an audio file with the audio library that ships with Blender."""
import numpy as np

MAX_SECONDS = 600


def detect(samples, rate, fps, sensitivity=1.5, gap=6):
    """samples: (n,) or (n, channels). Returns the frame numbers (from 0) where the loudness jumps."""
    samples = np.asarray(samples, dtype=np.float32)
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    hop = rate / fps
    count = int(len(samples) / hop)
    if count < 3:
        return []
    edges = (np.arange(count + 1) * hop).astype(np.int64)
    energy = np.array([np.sqrt(np.mean(samples[a:b] ** 2)) if b > a else 0.0 for a, b in zip(edges, edges[1:])])
    rise = np.maximum(0.0, np.diff(energy, prepend=0.0))
    if rise.max() <= 1e-4:
        return []
    window = max(3, int(fps * 2))
    local = np.convolve(rise, np.ones(window) / window, mode='same')
    threshold = local * sensitivity + rise.max() * 0.08
    beats = []
    for i in range(count):
        if rise[i] > threshold[i] and rise[i] >= rise[max(0, i - 2):i + 3].max():
            if not beats or i - beats[-1] >= gap:
                beats.append(i)
    return beats


def load(path, fps, sensitivity, gap):
    import aud
    sound = aud.Sound(path)
    rate = sound.specs[0]
    return detect(sound.limit(0, MAX_SECONDS).data(), rate, fps, sensitivity, gap)
