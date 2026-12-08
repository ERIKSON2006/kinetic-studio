# SPDX-License-Identifier: GPL-3.0-or-later
"""Writes clips as keyframes on the delta transforms, so the object's own transforms are never touched."""
import json
import math

import bpy
from bpy_extras import anim_utils
from mathutils import Euler, Quaternion

from . import fade, motion

KEY = "kinetic"
PATHS = ("delta_location", "delta_rotation_euler", "delta_rotation_quaternion", "delta_scale", fade.PATH)
MAX_FRAMES = 20000


def data(obj):
    raw = obj.get(KEY)
    return json.loads(raw) if raw else None


def clips(obj):
    found = data(obj)
    return found['clips'] if found else []


def channelbag(obj):
    anim = obj.animation_data
    if not anim or not anim.action or not anim.action_slot:
        return None
    return anim_utils.action_get_channelbag_for_slot(anim.action, anim.action_slot)


def delta_curves(obj):
    bag = channelbag(obj)
    return [f for f in bag.fcurves if f.data_path in PATHS] if bag else []


def problem(obj):
    """Why this object cannot be animated, or None."""
    if obj.library or obj.override_library:
        return "linked or library override"
    anim = obj.animation_data
    if anim and anim.action and anim.action.library:
        return "uses a linked action"
    if not obj.get(KEY) and (delta_curves(obj) or (anim and any(d.data_path in PATHS for d in anim.drivers))):
        return "already has its own delta animation or drivers"
    return None


def own_action(obj):
    """Duplicated objects can share an action. Give this object its own copy before editing it."""
    anim = obj.animation_data
    if anim and anim.action and anim.action.users - int(anim.action.use_fake_user) > 1:
        identifier = anim.action_slot.identifier if anim.action_slot else None
        anim.action = anim.action.copy()
        for slot in anim.action.slots:
            if slot.identifier == identifier:
                anim.action_slot = slot


def clear_curves(obj):
    if delta_curves(obj):
        own_action(obj)
        bag = channelbag(obj)
        for curve in [f for f in bag.fcurves if f.data_path in PATHS]:
            bag.fcurves.remove(curve)


def restore(obj, base):
    obj.delta_location = base['loc']
    obj.delta_rotation_euler = base['rot']
    obj.delta_rotation_quaternion = base['quat']
    obj.delta_scale = base['scale']


def write(obj, path, index, frames, values):
    anim = obj.animation_data or obj.animation_data_create()
    if not anim.action:
        anim.action = bpy.data.actions.new(obj.name + " Kinetic")
        anim.action[KEY] = True  # created by us, so removing may delete it again
    curve = anim.action.fcurve_ensure_for_datablock(obj, path, index=index)
    points = curve.keyframe_points
    points.add(len(frames))
    points.foreach_set('co', [v for pair in zip(frames, values) for v in pair])
    for point in points:
        point.interpolation = 'LINEAR'
    curve.update()


def drop_empty_action(obj):
    anim = obj.animation_data
    action = anim.action if anim else None
    bag = channelbag(obj)
    if action and action.get(KEY) and (not bag or not bag.fcurves):
        anim.action = None
        if not action.users:
            bpy.data.actions.remove(action)


def bake(obj, base, clip_list):
    """Replace this object's kinetic keyframes by the sum of clip_list. An empty list removes everything."""
    clear_curves(obj)
    restore(obj, base)
    if any(c.get("fade") for c in clip_list):
        fade.apply(obj)
    else:
        fade.restore(obj)
    if not clip_list:
        if KEY in obj:
            del obj[KEY]
        drop_empty_action(obj)
        return
    first = math.floor(min(motion.span(c)[0] for c in clip_list))
    last = math.ceil(max(motion.span(c)[1] for c in clip_list))
    # shortcut: one key per frame, capped; use sparse keys if someone needs very long clips
    frames = list(range(first, min(last, first + MAX_FRAMES) + 1))
    states = [motion.compose(clip_list, f) for f in frames]
    own_action(obj)
    if all(c["kind"] == "CAM" for c in clip_list):
        # keep camera angles continuous, so that no frame spins the long way round
        previous = Euler()
        for _loc, rot, _scale in states:
            turned = Euler(rot)
            turned.make_compatible(previous)
            rot[:] = turned[:]
            previous = turned
    channels = {"delta_location": [[base['loc'][i] + s[0][i] for s in states] for i in range(3)],
                "delta_scale": [[base['scale'][i] * max(s[2][i], 0.0001) for s in states] for i in range(3)]}
    if obj.rotation_mode == 'QUATERNION':
        quats = []
        for s in states:
            q = Euler(s[1]).to_quaternion() @ Quaternion(base['quat'])
            if quats:
                q.make_compatible(quats[-1])
            quats.append(q)
        channels["delta_rotation_quaternion"] = [[q[i] for q in quats] for i in range(4)]
    elif obj.rotation_mode != 'AXIS_ANGLE':
        channels["delta_rotation_euler"] = [[base['rot'][i] + s[1][i] for s in states] for i in range(3)]
    for path, rows in channels.items():
        for index, values in enumerate(rows):
            rest = getattr(obj, path)[index]
            if any(abs(v - rest) > 1e-6 for v in values):
                write(obj, path, index, frames, values)
    if any(c.get("fade") for c in clip_list) and fade.active(obj):
        write(obj, fade.PATH, 0, frames, [motion.opacity(clip_list, f) for f in frames])
    obj[KEY] = json.dumps({'base': base, 'clips': clip_list})


def base_of(obj):
    found = data(obj)
    if found:
        return found['base']
    return {'loc': list(obj.delta_location), 'rot': list(obj.delta_rotation_euler),
            'quat': list(obj.delta_rotation_quaternion), 'scale': list(obj.delta_scale)}


def add(obj, new_clips, replace=False):
    bake(obj, base_of(obj), ([] if replace else clips(obj)) + new_clips)


def remove(obj):
    found = data(obj)
    if found:
        bake(obj, found['base'], [])


def remove_clip(obj, index):
    found = data(obj)
    if not found or not 0 <= index < len(found['clips']):
        return False
    del found['clips'][index]
    bake(obj, found['base'], found['clips'])
    return True


def shift(obj, frames):
    found = data(obj)
    if found:
        # clips never start before frame 0; the whole object stops together so its timing stays intact
        frames = max(frames, -min(c['start'] for c in found['clips']))
        for clip in found['clips']:
            clip['start'] += frames
        bake(obj, found['base'], found['clips'])


def last_frame(objects):
    ends = [motion.span(c)[1] for obj in objects for c in clips(obj)]
    return math.ceil(max(ends)) if ends else None
