# SPDX-License-Identifier: GPL-3.0-or-later
"""Own presets: a named stack of clips. Imported files are checked field by field."""
import json
import math

from . import motion

LIMITS = {'start': (0, 100000), 'duration': (2, 5000), 'repeats': (1, 100), 'seed': (0, 10 ** 9),
          'distance': (0.0, 10000.0), 'angle': (0.0, math.tau), 'turns': (-20.0, 20.0)}
WHOLE = {'start', 'duration', 'repeats', 'seed'}


def clean(clip):
    """A safe copy of one clip, or ValueError."""
    if not isinstance(clip, dict):
        raise ValueError("clip is not an object")
    kind = clip.get('kind')
    table = motion.LOOPS if kind == 'LOOP' else motion.ENTRANCES
    if kind not in ('IN', 'OUT', 'LOOP') or clip.get('preset') not in table:
        raise ValueError("unknown clip type or preset")
    if clip.get('easing') not in motion.EASINGS or clip.get('axis') not in motion.AXES:
        raise ValueError("unknown easing or axis")
    result = {'kind': kind, 'preset': clip['preset'], 'easing': clip['easing'], 'axis': clip['axis'],
              'fade': bool(clip.get('fade'))}
    for name, (low, high) in LIMITS.items():
        value = clip.get(name)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            raise ValueError("bad value for " + name)
        result[name] = int(value) if name in WHOLE else float(value)
    return result


def pack(clips):
    """Clips of an object as a preset: only object clips, starting at 0."""
    usable = [clean(c) for c in clips if c['kind'] in ('IN', 'OUT', 'LOOP')]
    if usable:
        first = min(c['start'] for c in usable)
        for c in usable:
            c['start'] -= first
    return usable


def dumps(entries):
    return json.dumps({'kinetic_presets': 1, 'presets': [{'name': n, 'clips': c} for n, c in entries]}, indent=1)


def loads(text):
    """[(name, clips)] from a preset file, or ValueError."""
    data = json.loads(text)
    if not isinstance(data, dict) or data.get('kinetic_presets') != 1 or not isinstance(data.get('presets'), list):
        raise ValueError("not a Kinetic Studio preset file")
    result = []
    for entry in data['presets'][:200]:
        if not isinstance(entry, dict) or not isinstance(entry.get('clips'), list) or not entry['clips']:
            raise ValueError("preset without clips")
        result.append((str(entry.get('name', "Preset"))[:60], [clean(c) for c in entry['clips'][:20]]))
    return result
