# SPDX-License-Identifier: GPL-3.0-or-later
import math
import random

import bpy
from mathutils import Vector

from . import engine, motion, text

ORDERS = (('NAME', "Name", ""), ('X', "Left to Right", "Along X"), ('-X', "Right to Left", ""),
          ('Y', "Front to Back", "Along Y"), ('Z', "Bottom to Top", "Along Z"), ('-Z', "Top to Bottom", ""),
          ('CENTER', "Center Outward", "From the middle of the selection"),
          ('CURSOR', "From 3D Cursor", ""), ('DIAGONAL', "Diagonal", "From one corner to the other"),
          ('ANGLE', "Around Center", "Clockwise around the middle"), ('SIZE', "Small to Large", ""),
          ('RANDOM', "Random", ""), ('NONE', "All at Once", ""))

# key: (label, description, order, clips as (kind, preset, easing, duration, offset, repeats[, fade]))
RECIPES = {
    'REVEAL': ("Product Reveal", "Rise into view, then float", 'Z',
               (('IN', 'RISE', 'OUT', 30, 0, 1), ('LOOP', 'FLOAT', 'LINEAR', 60, 30, 2))),
    'SLAM': ("Logo Slam", "Drop in with a bounce, then pulse", 'X',
             (('IN', 'DROP', 'BOUNCE', 28, 0, 1), ('LOOP', 'PULSE', 'LINEAR', 30, 40, 3))),
    'ASSEMBLE': ("Assemble", "Pieces fly together and settle", 'RANDOM',
                 (('IN', 'FLY', 'EXPO', 40, 0, 1),)),
    'POPCORN': ("Popcorn", "Elastic pops in random order, then hop", 'RANDOM',
                (('IN', 'POP', 'ELASTIC', 30, 0, 1), ('LOOP', 'HOP', 'LINEAR', 24, 45, 3))),
    'VORTEX': ("Vortex", "Spiral in from the center outward", 'CENTER',
               (('IN', 'SPIRAL', 'SMOOTH', 45, 0, 1),)),
    'SHOW': ("Showtime", "Pop in, turn once, pop out", 'X',
             (('IN', 'POP', 'BACK', 20, 0, 1), ('LOOP', 'TURN', 'LINEAR', 60, 20, 1),
              ('OUT', 'POP', 'BACK', 20, 90, 1))),
    'DOMINO': ("Domino", "Hinge up one after another", 'X', (('IN', 'HINGE', 'BOUNCE', 28, 0, 1),)),
    'RAIN': ("Rain", "Drop from above in random order", 'RANDOM', (('IN', 'DROP', 'BOUNCE', 34, 0, 1),)),
    'WAVE': ("Wave", "A travelling float wave", 'X', (('LOOP', 'FLOAT', 'LINEAR', 40, 0, 4),)),
    'HACKER': ("Glitch In", "Flickering digital entrance", 'RANDOM', (('IN', 'GLITCH', 'LINEAR', 30, 0, 1),)),
    'TYPE': ("Typewriter", "One after another by name", 'NAME', (('IN', 'POP', 'BACK', 8, 0, 1),)),
    'SOFT': ("Soft Fade", "Fade in while rising gently", 'Z', (('IN', 'RISE', 'OUT', 36, 0, 1, True),)),
    'GHOST': ("Ghost", "Fade in, breathe, fade out", 'CENTER',
              (('IN', 'APPEAR', 'SMOOTH', 30, 0, 1, True), ('LOOP', 'BREATHE', 'LINEAR', 40, 30, 2),
               ('OUT', 'APPEAR', 'SMOOTH', 30, 110, 1, True))),
    'ROLLCALL': ("Roll Call", "Roll in, then nod", 'X',
                 (('IN', 'ROLL', 'OUT', 30, 0, 1), ('LOOP', 'NOD', 'LINEAR', 24, 40, 2))),
    'JELLY': ("Jelly Party", "Squash in, then wobble like jelly", 'RANDOM',
              (('IN', 'SQUASH', 'ELASTIC', 30, 0, 1), ('LOOP', 'JELLY', 'LINEAR', 30, 36, 3))),
    'TORNADO': ("Tornado", "Corkscrew up around the center", 'ANGLE', (('IN', 'CORKSCREW', 'OUT', 45, 0, 1),)),
    'WARP': ("Warp", "Whip in from the side while fading", 'DIAGONAL', (('IN', 'WHIP', 'EXPO', 22, 0, 1, True),)),
    'PARADE': ("Parade", "Arc in, then hop on the spot", 'X',
               (('IN', 'ARC', 'SMOOTH', 30, 0, 1), ('LOOP', 'HOP', 'LINEAR', 20, 36, 4))),
    'FINALE': ("Finale", "Everything flies away", 'RANDOM', (('OUT', 'FLY', 'EXPO', 36, 0, 1, True),)),
    'MACHINE': ("Machine", "Unfold, then quarter turns", 'Y',
                (('IN', 'UNFOLD', 'SMOOTH', 24, 0, 1), ('LOOP', 'QUARTER', 'LINEAR', 64, 30, 2))),
    'BALLOONS': ("Balloons", "Float up, then sway", 'RANDOM',
                 (('IN', 'BALLOON', 'OUT', 45, 0, 1), ('LOOP', 'SWAY', 'LINEAR', 50, 48, 2))),
    'SWOOP': ("Swoop", "Sweep in on a curve", 'X', (('IN', 'SWOOP', 'OUT', 32, 0, 1),)),
    'METEOR': ("Meteor Shower", "Streak in from above while fading", 'RANDOM',
               (('IN', 'METEOR', 'EXPO', 24, 0, 1, True),)),
    'BOOMERANG': ("Boomerang", "Fly in on a loop", 'X', (('IN', 'BOOMERANG', 'SMOOTH', 40, 0, 1),)),
    'DOORS': ("Open Doors", "Swing in like doors", 'X', (('IN', 'DOOR', 'BACK', 26, 0, 1),)),
    'DRILL': ("Drill Down", "Screw in from above", 'CENTER', (('IN', 'DRILL', 'OUT', 40, 0, 1),)),
    'STAMP': ("Stamp", "Slam down one by one", 'NAME', (('IN', 'STAMP', 'IN', 14, 0, 1),)),
    'PINWHEEL': ("Pinwheel", "Spin in, then float around", 'ANGLE',
                 (('IN', 'PINWHEEL', 'BACK', 30, 0, 1), ('LOOP', 'FLOATSPIN', 'LINEAR', 90, 34, 1))),
    'BLINDS': ("Blinds", "Rows flip open from the top", '-Z', (('IN', 'BLINDS', 'OUT', 22, 0, 1),)),
    'SNAKE': ("Snake", "Slither into place", 'X', (('IN', 'SNAKE', 'SMOOTH', 36, 0, 1),)),
    'SPRING': ("Spring Up", "Grow with a springy settle", 'CENTER', (('IN', 'GROW', 'SPRING', 36, 0, 1),)),
    'STOPMO': ("Stop Motion", "Choppy drop, hand made look", 'NAME', (('IN', 'DROP', 'STEPS', 30, 0, 1),)),
    'NEON': ("Neon Sign", "Fade on, then flicker", 'RANDOM',
             (('IN', 'APPEAR', 'LINEAR', 20, 0, 1, True), ('LOOP', 'FLICKER', 'LINEAR', 36, 24, 3))),
    'SPACE': ("Zero Gravity", "Gather, then drift", 'RANDOM',
              (('IN', 'FLY', 'OUT', 50, 0, 1), ('LOOP', 'ORBIT3D', 'LINEAR', 80, 55, 2))),
    'CREDITS': ("End Credits", "Fade in from the side, rise away", '-Z',
                (('IN', 'SLIDE', 'OUT', 30, 0, 1, True), ('OUT', 'RISE', 'SMOOTH', 30, 100, 1, True))),
    'POPOUT': ("Pop Out", "Wind up and vanish", '-X', (('OUT', 'POP', 'ANTICIPATE', 20, 0, 1),)),
    'DANCE': ("Dance Floor", "Stretch to the rhythm", 'RANDOM', (('LOOP', 'STRETCHY', 'LINEAR', 24, 0, 4),)),
}


def targets(context):
    return [o for o in context.selected_objects if o.type != 'CAMERA']


def ordered(context, objects, order, seed):
    objects = sorted(objects, key=lambda o: o.name)
    if order == 'RANDOM':
        random.Random(seed).shuffle(objects)
    elif order in {'X', 'Y', 'Z', '-X', '-Z'}:
        axis = "XYZ".index(order[-1])
        objects.sort(key=lambda o: o.matrix_world.translation[axis], reverse=order.startswith('-'))
    elif order == 'DIAGONAL':
        objects.sort(key=lambda o: sum(o.matrix_world.translation))
    elif order == 'SIZE':
        objects.sort(key=lambda o: o.dimensions.length)
    elif order == 'ANGLE' and objects:
        middle = sum((o.matrix_world.translation for o in objects), Vector()) / len(objects)
        objects.sort(key=lambda o: -math.atan2(o.matrix_world.translation.y - middle.y,
                                                o.matrix_world.translation.x - middle.x))
    elif order in {'CENTER', 'CURSOR'} and objects:
        if order == 'CURSOR':
            point = context.scene.cursor.location
        else:
            point = sum((o.matrix_world.translation for o in objects), Vector()) / len(objects)
        objects.sort(key=lambda o: (o.matrix_world.translation - point).length)
    return objects


def make_clip(settings, kind, preset, easing, start, duration, repeats, seed, fade=False):
    rng = random.Random(seed * 31 + 7)

    def spread(value):
        return value * (1 + rng.uniform(-settings.variation, settings.variation))

    return {'kind': kind, 'preset': preset, 'easing': easing, 'start': start, 'duration': duration,
            'repeats': repeats, 'seed': seed, 'distance': min(10000.0, spread(settings.distance)),
            'angle': min(math.tau, spread(settings.angle)), 'turns': settings.turns, 'axis': settings.axis,
            'fade': bool(fade) and kind != 'LOOP'}


def apply_clips(operator, context, specs, order):
    """specs: (kind, preset, easing, duration, offset, repeats). Staggers them over the selection."""
    scene = context.scene
    s = scene.kinetic
    frame = scene.frame_current
    scene.frame_set(s.start)
    context.view_layer.update()
    usable, skipped = [], []
    for obj in targets(context):
        reason = engine.problem(obj)
        if reason:
            skipped.append(f"{obj.name} ({reason})")
        else:
            usable.append(obj)
    queue = ordered(context, usable, order, s.seed)
    if s.reverse:
        queue.reverse()
    beats = [int(b) for b in s.beats.split(",") if b] if s.on_beats else []
    jitter = random.Random(s.seed)
    for place, obj in enumerate(queue):
        delay = 0 if order == 'NONE' else place * s.stagger
        if beats and order != 'NONE':
            # one beat per object; after the last beat start over, one stagger later
            rounds, index = divmod(place, len(beats))
            delay = beats[index] - beats[0] + rounds * (beats[-1] - beats[0] + s.stagger)
        delay += jitter.randint(0, s.jitter)
        begin = beats[0] if beats else s.start
        engine.add(obj, [make_clip(s, kind, preset, easing, begin + offset + delay, duration, repeats,
                                   s.seed * 1000 + place, fade[0] if fade else s.fade)
                         for kind, preset, easing, duration, offset, repeats, *fade in specs], s.replace)
    end = engine.last_frame(usable)
    if s.extend and end and end > scene.frame_end:
        scene.frame_end = end
    scene.frame_set(frame)
    if not usable:
        operator.report({'WARNING'}, "Nothing to animate: " + ", ".join(skipped[:3]))
        return {'CANCELLED'}
    if skipped:
        operator.report({'WARNING'}, f"Animated {len(usable)}, skipped: " + ", ".join(skipped[:3]))
    else:
        operator.report({'INFO'}, f"Animated {len(usable)} objects")
    return {'FINISHED'}


class KIN_OT_animate(bpy.types.Operator):
    bl_idname = "kinetic.animate"
    bl_label = "Animate Selection"
    bl_description = "Add the chosen animation to all selected objects"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(targets(context))

    def execute(self, context):
        s = context.scene.kinetic
        if s.kind == 'LOOP':
            spec = ('LOOP', s.loop, 'LINEAR', s.period, 0, s.repeats)
        else:
            easing = motion.ENTRANCES[s.entrance][2] if s.easing == 'AUTO' else s.easing
            spec = (s.kind, s.entrance, easing, s.duration, 0, 1)
        return apply_clips(self, context, (spec,), s.order)


class KIN_OT_recipe(bpy.types.Operator):
    bl_idname = "kinetic.recipe"
    bl_label = "Apply Recipe"
    bl_options = {'REGISTER', 'UNDO'}

    recipe: bpy.props.EnumProperty(items=tuple((k, v[0], v[1]) for k, v in RECIPES.items()))

    @classmethod
    def description(cls, context, properties):
        return RECIPES[properties.recipe][1]

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(targets(context))

    def execute(self, context):
        _label, _tip, order, specs = RECIPES[self.recipe]
        specs = tuple(spec if len(spec) > 6 else spec + (False,) for spec in specs)
        return apply_clips(self, context, specs, order)


def animated(context):
    return context.mode == 'OBJECT' and any(o.get(engine.KEY) for o in context.selected_objects)


class KIN_OT_remove(bpy.types.Operator):
    bl_idname = "kinetic.remove"
    bl_label = "Remove Animation"
    bl_description = "Remove all Kinetic Studio animation from the selection. Your own keyframes stay"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return animated(context)

    def execute(self, context):
        for obj in context.selected_objects:
            if not engine.problem(obj):
                engine.remove(obj)
        return {'FINISHED'}


class KIN_OT_remove_clip(bpy.types.Operator):
    bl_idname = "kinetic.remove_clip"
    bl_label = "Remove Clip"
    bl_description = "Remove this clip from the active object"
    bl_options = {'REGISTER', 'UNDO'}

    index: bpy.props.IntProperty()

    def execute(self, context):
        obj = context.active_object
        if not obj or engine.problem(obj) or not engine.remove_clip(obj, self.index):
            return {'CANCELLED'}
        context.scene.frame_set(context.scene.frame_current)
        return {'FINISHED'}


class KIN_OT_shift(bpy.types.Operator):
    bl_idname = "kinetic.shift"
    bl_label = "Shift Timing"
    bl_description = "Move the Kinetic Studio animation of the selection earlier or later"
    bl_options = {'REGISTER', 'UNDO'}

    direction: bpy.props.IntProperty(default=1)

    @classmethod
    def poll(cls, context):
        return animated(context)

    def execute(self, context):
        for obj in context.selected_objects:
            if not engine.problem(obj):
                engine.shift(obj, self.direction * context.scene.kinetic.shift)
        context.scene.frame_set(context.scene.frame_current)
        return {'FINISHED'}


class KIN_OT_fit(bpy.types.Operator):
    bl_idname = "kinetic.fit"
    bl_label = "Fit Scene End"
    bl_description = "Set the end frame to the last frame of all Kinetic Studio animation"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        end = engine.last_frame(context.scene.objects)
        if end is None:
            self.report({'WARNING'}, "No Kinetic Studio animation in this scene")
            return {'CANCELLED'}
        context.scene.frame_end = max(end, context.scene.frame_start)
        return {'FINISHED'}


def camera_of(context):
    obj = context.active_object
    if obj and obj.type == 'CAMERA' and obj.select_get():
        return obj
    return context.scene.camera


class KIN_OT_camera(bpy.types.Operator):
    bl_idname = "kinetic.camera"
    bl_label = "Add Camera Move"
    bl_description = "Add a camera move to the selected camera or the scene camera"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(camera_of(context))

    def execute(self, context):
        scene = context.scene
        s = scene.kinetic
        cam = camera_of(context)
        reason = engine.problem(cam)
        if not reason and (cam.parent or cam.constraints):
            reason = "has a parent or constraints"
        if reason:
            self.report({'WARNING'}, f"{cam.name} {reason}")
            return {'CANCELLED'}
        frame = scene.frame_current
        scene.frame_set(s.camera_start)
        context.view_layer.update()
        point = (s.target.matrix_world.translation if s.target else scene.cursor.location).copy()
        existing = [] if s.replace else engine.clips(cam)
        # own position plus where earlier moves leave the camera at the start of this one
        position = cam.location + Vector(engine.base_of(cam)['loc'])
        offset = position + motion.compose(existing, s.camera_start)[0] - point
        scene.frame_set(frame)
        if offset.length < 1e-4:
            self.report({'WARNING'}, "The camera sits on its target. Move the 3D cursor or pick a target")
            return {'CANCELLED'}
        clip = {'kind': 'CAM', 'preset': s.move, 'easing': s.camera_easing, 'start': s.camera_start,
                'duration': s.camera_duration, 'repeats': 1, 'seed': s.seed, 'offset': list(offset),
                'angle': s.orbit, 'amount': s.dolly, 'height': s.crane, 'strength': s.shake,
                'order': cam.rotation_mode if len(cam.rotation_mode) == 3 else 'XYZ'}
        engine.add(cam, [clip], s.replace)
        scene.camera = cam
        if s.extend:
            scene.frame_end = max(scene.frame_end, engine.last_frame([cam]))
        scene.frame_set(frame)
        return {'FINISHED'}


class KIN_OT_split(bpy.types.Operator):
    bl_idname = "kinetic.split_text"
    bl_label = "Split Text into Letters"
    bl_description = "Create one text object per character, ready to animate. The original is hidden"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return context.mode == 'OBJECT' and bool(obj) and obj.type == 'FONT' and obj.select_get()

    def execute(self, context):
        obj = context.active_object
        reason = text.unsupported(obj)
        if reason:
            self.report({'WARNING'}, reason)
            return {'CANCELLED'}
        _anchor, letters = text.split(context, obj)
        for other in context.selected_objects:
            other.select_set(False)
        for letter in letters:
            letter.select_set(True)
        if letters:
            context.view_layer.objects.active = letters[0]
        context.scene.kinetic.order = 'NAME'
        self.report({'INFO'}, f"{len(letters)} letters selected")
        return {'FINISHED'}


class KIN_OT_play(bpy.types.Operator):
    bl_idname = "kinetic.play"
    bl_label = "Play"
    bl_description = "Jump to the start frame and play, or stop the playback"

    def execute(self, context):
        if not context.screen:
            return {'CANCELLED'}
        if not context.screen.is_animation_playing:
            context.scene.frame_set(context.scene.kinetic.start)
        bpy.ops.screen.animation_play()
        return {'FINISHED'}


classes = (KIN_OT_animate, KIN_OT_recipe, KIN_OT_remove, KIN_OT_remove_clip, KIN_OT_shift, KIN_OT_fit,
           KIN_OT_camera, KIN_OT_split, KIN_OT_play)
