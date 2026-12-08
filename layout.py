# SPDX-License-Identifier: GPL-3.0-or-later
"""Arrange objects into shapes, and show them one after another."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from . import engine, motion, ops

SHAPES = (('GRID', "Grid", ""), ('LINE', "Line", ""), ('CIRCLE', "Circle", ""), ('SPIRAL', "Spiral", ""),
          ('SPHERE', "Sphere", ""), ('CLOUD', "Random Cloud", ""))


def positions(shape, count, spacing, columns=0, seed=0):
    """count points around the origin."""
    if shape == 'LINE':
        return [Vector(((i - (count - 1) / 2) * spacing, 0, 0)) for i in range(count)]
    if shape == 'GRID':
        columns = columns or math.ceil(math.sqrt(count))
        rows = math.ceil(count / columns)
        wide = min(columns, count)
        return [Vector(((i % columns - (wide - 1) / 2) * spacing, ((rows - 1) / 2 - i // columns) * spacing, 0))
                for i in range(count)]
    if shape == 'CIRCLE':
        radius = spacing * count / math.tau if count > 1 else 0
        return [Vector((math.cos(math.tau * i / count) * radius, math.sin(math.tau * i / count) * radius, 0))
                for i in range(count)]
    if shape == 'SPIRAL':
        return [Vector((math.cos(i * 2.39996), math.sin(i * 2.39996), 0)) * (spacing * 0.65 * math.sqrt(i))
                for i in range(count)]
    if shape == 'SPHERE':
        radius = spacing * math.sqrt(count) / 3 if count > 1 else 0
        points = []
        for i in range(count):
            z = 1 - 2 * (i + 0.5) / count
            r = math.sqrt(1 - z * z)
            points.append(Vector((r * math.cos(i * 2.39996), r * math.sin(i * 2.39996), z)) * radius)
        return points
    rng = random.Random(seed)
    half = spacing * count ** (1 / 3) / 2
    return [Vector((rng.uniform(-half, half), rng.uniform(-half, half), rng.uniform(-half, half)))
            for _ in range(count)]


def blocked(obj):
    """Why moving this object would have no effect or be unsafe, or None."""
    if obj.library or obj.override_library:
        return "linked"
    if obj.constraints:
        return "has constraints"
    anim = obj.animation_data
    bag = engine.channelbag(obj)
    if (bag and any(f.data_path == "location" for f in bag.fcurves)) or \
            (anim and any(d.data_path == "location" for d in anim.drivers)):
        return "location is animated"
    return None


class KIN_OT_arrange(bpy.types.Operator):
    bl_idname = "kinetic.arrange"
    bl_label = "Arrange"
    bl_description = "Move the selected objects into a shape around their middle"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and len(ops.targets(context)) > 1

    def execute(self, context):
        s = context.scene.kinetic
        context.view_layer.update()
        selected = ops.targets(context)
        # children of selected objects follow their parent
        movable = [o for o in selected if not blocked(o) and o.parent not in selected]
        if not movable:
            self.report({'WARNING'}, "Nothing to arrange: location is animated or constrained")
            return {'CANCELLED'}
        queue = ops.ordered(context, movable, s.order, s.seed)
        rest = {}
        for obj in queue:
            parent = obj.parent.matrix_world @ obj.matrix_parent_inverse if obj.parent else Matrix()
            delta = Vector(engine.base_of(obj)['loc'])
            rest[obj] = (parent, delta, parent @ (obj.location + delta))
        middle = sum((v[2] for v in rest.values()), Vector()) / len(queue)
        for obj, point in zip(queue, positions(s.shape, len(queue), s.spacing, s.columns, s.seed)):
            parent, delta, _old = rest[obj]
            obj.location = parent.inverted_safe() @ (middle + point) - delta
        skipped = len(selected) - len(movable)
        self.report({'INFO'}, f"Arranged {len(movable)} objects" + (f", skipped {skipped}" if skipped else ""))
        return {'FINISHED'}


class KIN_OT_sequence(bpy.types.Operator):
    bl_idname = "kinetic.sequence"
    bl_label = "Show One After Another"
    bl_description = ("Each object enters, stays and leaves before the next one. "
                      "Replaces earlier entrances and exits")
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(ops.targets(context))

    def execute(self, context):
        scene = context.scene
        s = scene.kinetic
        context.view_layer.update()
        usable = [o for o in ops.targets(context) if not engine.problem(o)]
        if not usable:
            self.report({'WARNING'}, "Nothing to animate")
            return {'CANCELLED'}
        queue = ops.ordered(context, usable, s.order, s.seed)
        if s.reverse:
            queue.reverse()
        move = s.duration
        turn = 2 * move + s.hold
        step = max(1, turn - s.overlap)
        total = step * (len(queue) - 1) + turn
        easing = motion.ENTRANCES[s.entrance][2] if s.easing == 'AUTO' else s.easing
        for place, obj in enumerate(queue):
            on = place * step
            last = s.keep_last and place == len(queue) - 1

            def clip(kind, start):
                return ops.make_clip(s, kind, s.entrance, easing, start, move, 1, s.seed * 1000 + place, s.fade)

            new = [clip('IN', s.start + on)]
            if not last:
                new.append(clip('OUT', s.start + on + turn - move))
            new.append({'kind': 'GATE', 'preset': 'TURN', 'start': s.start, 'duration': total, 'repeats': 1,
                        'on': on, 'off': total if last else on + turn})
            kept = [] if s.replace else [c for c in engine.clips(obj) if c['kind'] not in ('IN', 'OUT', 'GATE')]
            engine.bake(obj, engine.base_of(obj), kept + new)
        if s.extend:
            scene.frame_end = max(scene.frame_end, engine.last_frame(queue))
        scene.frame_set(scene.frame_current)
        self.report({'INFO'}, f"Sequence of {len(queue)} objects, {total} frames")
        return {'FINISHED'}


class KIN_PT_layout(bpy.types.Panel):
    bl_idname = "KIN_PT_layout"
    bl_label = "Arrange and Sequence"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Kinetic"
    bl_order = 8
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        s = context.scene.kinetic
        layout.use_property_split = True
        layout.use_property_decorate = False
        column = layout.column()
        for name in ("shape", "spacing"):
            column.prop(s, name)
        if s.shape == 'GRID':
            column.prop(s, "columns")
        layout.operator("kinetic.arrange", icon='MESH_GRID')
        layout.separator()
        column = layout.column()
        column.label(text="Preset and duration from Animate")
        for name in ("hold", "overlap", "keep_last"):
            column.prop(s, name)
        layout.operator("kinetic.sequence", icon='SEQUENCE')


classes = (KIN_OT_arrange, KIN_OT_sequence, KIN_PT_layout)
