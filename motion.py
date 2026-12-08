# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure motion math: easings, presets and the composition of several clips at one frame."""
import math
import random

from mathutils import Matrix, Vector

from . import extra

TAU = math.tau


def _bounce(t):
    n, d = 7.5625, 2.75
    if t < 1 / d:
        return n * t * t
    if t < 2 / d:
        t -= 1.5 / d
        return n * t * t + 0.75
    if t < 2.5 / d:
        t -= 2.25 / d
        return n * t * t + 0.9375
    t -= 2.625 / d
    return n * t * t + 0.984375


EASINGS = {
    'LINEAR': ("Linear", lambda t: t),
    'SMOOTH': ("Smooth", lambda t: t * t * (3 - 2 * t)),
    'OUT': ("Ease Out", lambda t: 1 - (1 - t) ** 3),
    'EXPO': ("Snappy", lambda t: 1 - 2 ** (-10 * t)),
    'BACK': ("Overshoot", lambda t: 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2),
    'ELASTIC': ("Elastic", lambda t: 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * TAU / 3) + 1),
    'BOUNCE': ("Bounce", _bounce),
    'IN': ("Ease In", lambda t: t ** 3),
    'INOUT': ("Ease In Out", lambda t: 4 * t ** 3 if t < 0.5 else 1 - (2 - 2 * t) ** 3 / 2),
    'CIRC': ("Circular", lambda t: math.sqrt(1 - (t - 1) ** 2)),
    'QUINT': ("Sharp", lambda t: 1 - (1 - t) ** 5),
    'ANTICIPATE': ("Anticipate", lambda t: t * t * (2.70158 * t - 1.70158)),
    'SPRING': ("Spring", lambda t: 1 - math.cos(t * math.pi * 4.5) * math.exp(-6 * t)),
    'STEPS': ("Stepped", lambda t: math.floor(t * 6) / 6),
}


def ease(name, t):
    t = min(1.0, max(0.0, t))
    if t in (0.0, 1.0):
        return t  # exact rest pose at both ends
    return EASINGS[name][1](t)


def state(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Vector(loc), Vector(rot), Vector(scale)


def _unit(seed):
    rng = random.Random(seed)
    v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 1)))
    return v.normalized() if v.length > 1e-6 else Vector((0, 0, 1))


AXES = {'+X': (1, 0, 0), '-X': (-1, 0, 0), '+Y': (0, 1, 0), '-Y': (0, -1, 0), '+Z': (0, 0, 1), '-Z': (0, 0, -1)}


# Entrance presets: p runs from 0 (start) to 1 (rest pose). Exits play the same motion backwards.
def pop(p, c):
    return state(scale=(p, p, p))


def grow(p, c):
    return state(scale=(1, 1, p))


def stretch(p, c):
    return state(scale=(p, 1, 1))


def slide(p, c):
    return state(loc=Vector(AXES[c['axis']]) * (c['distance'] * (1 - p)))


def drop(p, c):
    return state(loc=(0, 0, c['distance'] * (1 - p)), scale=(min(1, p * 4),) * 3)


def rise(p, c):
    return state(loc=(0, 0, -c['distance'] * (1 - p)), scale=(p, p, p))


def spin(p, c):
    return state(rot=(0, 0, c['turns'] * TAU * (1 - p)), scale=(p, p, p))


def flip(p, c):
    return state(rot=(c['angle'] * 2 * (1 - p), 0, 0), scale=(min(1, p * 3),) * 3)


def swing_in(p, c):
    return state(rot=(0, c['angle'] * (1 - p), 0), scale=(min(1, p * 3),) * 3)


def fly(p, c):
    rng = random.Random(c['seed'] + 1)
    turn = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * TAU
    return state(loc=_unit(c['seed']) * (c['distance'] * 2 * (1 - p)), rot=turn * (1 - p),
                 scale=(min(1, p * 2),) * 3)


def squash(p, c):
    wide = p * (1 + 0.8 * (1 - p))
    return state(scale=(wide, wide, p * p))


def spiral(p, c):
    r, a = c['distance'] * (1 - p), c['turns'] * TAU * (1 - p)
    return state(loc=(r * math.cos(a), r * math.sin(a), r * 0.5), rot=(0, 0, a), scale=(p, p, p))


# Loop presets: t counts periods. Every preset is periodic, so whole periods end in the rest pose.
def float_loop(t, c):
    return state(loc=(0, 0, math.sin(TAU * t) * c['distance'] * 0.15))


def turntable(t, c):
    return state(rot=(0, 0, TAU * t))


def pulse(t, c):
    s = 1 + 0.15 * (1 - math.cos(TAU * t)) / 2
    return state(scale=(s, s, s))


def wiggle(t, c):
    rng = random.Random(c['seed'])
    v = []
    for _ in range(6):
        harmonic, phase = rng.randint(1, 3), rng.uniform(0, TAU)
        v.append(math.sin(TAU * harmonic * t + phase) - math.sin(phase))
    return state(loc=Vector(v[:3]) * c['distance'] * 0.04, rot=Vector(v[3:]) * c['angle'] * 0.08)


def pendulum(t, c):
    return state(rot=(0, math.sin(TAU * t) * c['angle'] * 0.3, 0))


def circle(t, c):
    r = c['distance'] * 0.25
    return state(loc=(r * (math.cos(TAU * t) - 1), r * math.sin(TAU * t), 0))


def hop(t, c):
    f = t % 1.0
    squeeze = max(0.0, 1 - min(f, 1 - f) * 8) * min(1.0, t * 8) * 0.25
    if abs(t - round(t)) < 1e-9:
        squeeze = 0.0  # whole periods are the rest pose
    return state(loc=(0, 0, abs(math.sin(math.pi * f)) * c['distance'] * 0.4),
                 scale=(1 + squeeze, 1 + squeeze, 1 - squeeze))


def heartbeat(t, c):
    f = t % 1.0
    beat = sum(math.sin(math.pi * (f - a) / 0.15) for a in (0.0, 0.25) if a <= f <= a + 0.15)
    s = 1 + 0.2 * beat
    return state(scale=(s, s, s))


def wobble(t, c):
    return state(rot=(math.sin(TAU * t) * c['angle'] * 0.2, (math.cos(TAU * t) - 1) * c['angle'] * 0.1, 0))


ENTRANCES = {
    'POP': ("Pop", pop, 'BACK'), 'GROW': ("Grow Up", grow, 'OUT'), 'STRETCH': ("Stretch", stretch, 'EXPO'),
    'SLIDE': ("Slide", slide, 'EXPO'), 'DROP': ("Drop", drop, 'BOUNCE'), 'RISE': ("Rise", rise, 'OUT'),
    'SPIN': ("Spin", spin, 'OUT'), 'FLIP': ("Flip", flip, 'BACK'), 'SWING': ("Swing", swing_in, 'ELASTIC'),
    'FLY': ("Fly Together", fly, 'EXPO'), 'SQUASH': ("Squash", squash, 'ELASTIC'),
    'SPIRAL': ("Spiral", spiral, 'SMOOTH'),
}
LOOPS = {
    'FLOAT': ("Float", float_loop), 'TURN': ("Turntable", turntable), 'PULSE': ("Pulse", pulse),
    'WIGGLE': ("Wiggle", wiggle), 'PENDULUM': ("Pendulum", pendulum), 'CIRCLE': ("Circle", circle),
    'HOP': ("Hop", hop), 'HEARTBEAT': ("Heartbeat", heartbeat), 'WOBBLE': ("Wobble", wobble),
}
ENTRANCES.update(extra.ENTRANCES)
LOOPS.update(extra.LOOPS)
CAMERAS = {'ORBIT': "Orbit", 'DOLLY': "Dolly", 'CRANE': "Crane", 'SHAKE': "Handheld", 'PAN': "Pan",
           'TILT': "Tilt", 'TRUCK': "Truck", 'PEDESTAL': "Pedestal", 'ROLL': "Roll", 'HELIX': "Helix"}
BEATS = {'PUNCH': "Punch", 'JUMP': "Jump", 'SQUISH': "Squish", 'KICK': "Kick Turn"}


def camera(clip, u):
    """Camera moves. offset is the camera position relative to its target."""
    offset = Vector(clip['offset'])
    move = clip['preset']
    if move == 'SHAKE':
        rng = random.Random(clip['seed'])
        envelope = min(1.0, u * 8, (1 - u) * 8) if 0 < u < 1 else 0.0
        v = []
        for _ in range(6):
            a, b = rng.uniform(0, TAU), rng.uniform(0, TAU)
            seconds = u * clip['duration'] / 24
            v.append((math.sin(TAU * 1.1 * seconds + a) + 0.5 * math.sin(TAU * 2.7 * seconds + b)) * envelope)
        return state(loc=Vector(v[:3]) * clip['strength'] * 0.05, rot=Vector(v[3:]) * clip['strength'] * 0.012)
    e = ease(clip['easing'], u)
    if move == 'ORBIT':
        angle = clip['angle'] * e
        return state(loc=Matrix.Rotation(angle, 3, 'Z') @ offset - offset, rot=(0, 0, angle))
    if move == 'DOLLY':
        return state(loc=-offset * (clip['amount'] * e))
    up = Vector((0, 0, 1))
    forward = (-offset).normalized()
    right = forward.cross(up)
    right = right.normalized() if right.length > 1e-6 else Vector((1, 0, 0))
    if move == 'PAN':
        return state(rot=(0, 0, clip['angle'] * e))
    if move in ('TILT', 'ROLL'):
        axis = right if move == 'TILT' else forward
        turn = Matrix.Rotation(clip['angle'] * (0.5 if move == 'TILT' else 1) * e, 3, axis)
        return state(rot=Vector(turn.to_euler(clip['order'])))
    if move == 'TRUCK':
        return state(loc=right * (clip['height'] * e))
    if move == 'PEDESTAL':
        return state(loc=up * (clip['height'] * e))
    if move == 'HELIX':
        raised = offset * (1 - clip['amount'] * e) + up * (clip['height'] * e)
        around = Matrix.Rotation(clip['angle'] * e, 3, 'Z')
        turn = around @ (-offset).rotation_difference(-raised).to_matrix()
        return state(loc=around @ raised - offset, rot=Vector(turn.to_euler(clip['order'])))
    raised = offset + Vector((0, 0, clip['height'] * e))
    turn = (-offset).rotation_difference(-raised)
    return state(loc=raised - offset, rot=Vector(turn.to_euler(clip['order'])))


def beat(clip, frame):
    """A short hit after every beat that fades out over 'decay' frames. Beats are relative to the start."""
    since = [frame - clip['start'] - b for b in clip['beats'] if 0 <= frame - clip['start'] - b < clip['decay']]
    if not since:
        return state()
    t = min(since) / clip['decay']
    k = (1 - t) ** 2 * clip['strength']
    move = clip['preset']
    if move == 'PUNCH':
        return state(scale=(1 + 0.35 * k,) * 3)
    if move == 'JUMP':
        return state(loc=(0, 0, math.sin(math.pi * t) * clip['strength']))
    if move == 'SQUISH':
        return state(scale=(1 + 0.3 * k, 1 + 0.3 * k, max(0.05, 1 - 0.35 * k)))
    return state(rot=(0, 0, 0.5 * k))


def span(clip):
    """First and last frame of a clip."""
    return clip['start'], clip['start'] + clip['duration'] * (clip['repeats'] if clip['kind'] == 'LOOP' else 1)


def evaluate(clip, frame):
    if clip['kind'] == 'BEAT':
        return beat(clip, frame)
    if clip['kind'] == 'GATE':
        # hides an object outside its turn in a sequence
        shown = clip['on'] <= frame - clip['start'] <= clip['off']
        return state() if shown else state(scale=(0, 0, 0))
    first, last = span(clip)
    u = min(1.0, max(0.0, (frame - first) / (last - first)))
    kind = clip['kind']
    if kind == 'CAM':
        return camera(clip, u)
    if kind == 'LOOP':
        return LOOPS[clip['preset']][1](u * clip['repeats'], clip)
    t = u if kind == 'IN' else 1 - u
    return ENTRANCES[clip['preset']][1](ease(clip['easing'], t), clip)


def opacity(clips, frame):
    """Visibility from all clips that fade, 0 to 1."""
    value = 1.0
    for clip in clips:
        if clip.get('fade') and clip['kind'] in ('IN', 'OUT'):
            first, last = span(clip)
            u = min(1.0, max(0.0, (frame - first) / (last - first)))
            value *= u if clip['kind'] == 'IN' else 1 - u
    return value


def compose(clips, frame):
    """Offsets of all clips together: locations and rotations add up, scales multiply."""
    loc, rot, scale = state()
    for clip in clips:
        l, r, s = evaluate(clip, frame)
        loc += l
        rot += r
        scale = Vector((scale.x * s.x, scale.y * s.y, scale.z * s.z))
    return loc, rot, scale
