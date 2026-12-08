# SPDX-License-Identifier: GPL-3.0-or-later
"""Clip editing, copying, own presets and music beats."""
import json
import os

import bpy
from bpy_extras.io_utils import ExportHelper, ImportHelper

from . import beat, engine, motion, ops, presets


def active_clips(context):
    obj = context.active_object
    return engine.clips(obj) if obj else []


def refresh(context):
    context.scene.frame_set(context.scene.frame_current)


class KIN_OT_edit_clip(bpy.types.Operator):
    bl_idname = "kinetic.edit_clip"
    bl_label = "Edit Clip"
    bl_description = "Change timing and easing of this clip"
    bl_options = {'REGISTER', 'UNDO'}

    index: bpy.props.IntProperty(options={'HIDDEN'})
    start: bpy.props.IntProperty(name="Start Frame", min=0)
    duration: bpy.props.IntProperty(name="Duration", min=2, max=20000)
    repeats: bpy.props.IntProperty(name="Repeats", min=1, max=100)
    easing: bpy.props.EnumProperty(name="Easing", items=tuple((k, v[0], "") for k, v in motion.EASINGS.items()))
    fade: bpy.props.BoolProperty(name="Fade")

    def invoke(self, context, event):
        found = active_clips(context)
        if not 0 <= self.index < len(found):
            return {'CANCELLED'}
        clip = found[self.index]
        self.start, self.duration = clip['start'], clip['duration']
        self.repeats = clip.get('repeats', 1)
        self.easing = clip.get('easing') if clip.get('easing') in motion.EASINGS else 'LINEAR'
        self.fade = bool(clip.get('fade'))
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        obj = context.active_object
        found = engine.data(obj) if obj else None
        if not found or engine.problem(obj) or not 0 <= self.index < len(found['clips']):
            return {'CANCELLED'}
        clip = found['clips'][self.index]
        # only values that were really set, so scripts can change a single field
        for name in ("start", "duration", "repeats", "easing", "fade"):
            if self.properties.is_property_set(name):
                clip[name] = getattr(self, name)
        engine.bake(obj, found['base'], found['clips'])
        refresh(context)
        return {'FINISHED'}


def place_clips(operator, context, clips):
    """Add copies of clips (starting at 0) to the selection, staggered like the presets."""
    s = context.scene.kinetic
    usable = [o for o in ops.targets(context) if not engine.problem(o)]
    if not usable or not clips:
        operator.report({'WARNING'}, "Nothing to apply")
        return {'CANCELLED'}
    for place, obj in enumerate(ops.ordered(context, usable, s.order, s.seed)):
        delay = 0 if s.order == 'NONE' else place * s.stagger
        engine.add(obj, [dict(c, start=s.start + c['start'] + delay, seed=s.seed * 1000 + place) for c in clips],
                   s.replace)
    if s.extend:
        context.scene.frame_end = max(context.scene.frame_end, engine.last_frame(usable))
    refresh(context)
    operator.report({'INFO'}, f"Animated {len(usable)} objects")
    return {'FINISHED'}


class KIN_OT_copy(bpy.types.Operator):
    bl_idname = "kinetic.copy_clips"
    bl_label = "Copy to Selected"
    bl_description = "Give the other selected objects the clips of the active object, with stagger and order"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(active_clips(context)) and len(context.selected_objects) > 1

    def execute(self, context):
        source = context.active_object
        clips = presets.pack(engine.clips(source))
        selected = source.select_get()
        source.select_set(False)
        try:
            return place_clips(self, context, clips)
        finally:
            source.select_set(selected)


class KIN_Preset(bpy.types.PropertyGroup):
    clips: bpy.props.StringProperty()


def store(scene, name, clips):
    item = scene.kinetic_presets.add()
    item.name, item.clips = name, json.dumps(clips)


class KIN_OT_preset_save(bpy.types.Operator):
    bl_idname = "kinetic.preset_save"
    bl_label = "Save as Preset"
    bl_description = "Store the clips of the active object as your own preset"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return any(c['kind'] in ('IN', 'OUT', 'LOOP') for c in active_clips(context))

    def execute(self, context):
        s = context.scene.kinetic
        name = s.preset_name.strip() or f"Preset {len(context.scene.kinetic_presets) + 1}"
        store(context.scene, name, presets.pack(active_clips(context)))
        s.preset_name = ""
        return {'FINISHED'}


class KIN_OT_preset_apply(bpy.types.Operator):
    bl_idname = "kinetic.preset_apply"
    bl_label = "Apply Preset"
    bl_description = "Apply this preset to the selected objects"
    bl_options = {'REGISTER', 'UNDO'}

    index: bpy.props.IntProperty()

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(ops.targets(context))

    def execute(self, context):
        items = context.scene.kinetic_presets
        if not 0 <= self.index < len(items):
            return {'CANCELLED'}
        try:
            clips = [presets.clean(c) for c in json.loads(items[self.index].clips)]
        except ValueError as error:
            self.report({'ERROR'}, f"Broken preset: {error}")
            return {'CANCELLED'}
        return place_clips(self, context, clips)


class KIN_OT_preset_delete(bpy.types.Operator):
    bl_idname = "kinetic.preset_delete"
    bl_label = "Delete Preset"
    bl_description = "Delete this preset"
    bl_options = {'REGISTER', 'UNDO'}

    index: bpy.props.IntProperty()

    def execute(self, context):
        if not 0 <= self.index < len(context.scene.kinetic_presets):
            return {'CANCELLED'}
        context.scene.kinetic_presets.remove(self.index)
        return {'FINISHED'}


class KIN_OT_preset_export(bpy.types.Operator, ExportHelper):
    bl_idname = "kinetic.preset_export"
    bl_label = "Export Presets"
    bl_description = "Write all presets of this scene to a file"
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={'HIDDEN'})

    @classmethod
    def poll(cls, context):
        return len(context.scene.kinetic_presets) > 0

    def execute(self, context):
        try:
            entries = [(i.name, json.loads(i.clips)) for i in context.scene.kinetic_presets]
            with open(self.filepath, "w", encoding="utf-8") as file:
                file.write(presets.dumps(entries))
        except (OSError, ValueError) as error:
            self.report({'ERROR'}, f"Export failed: {error}")
            return {'CANCELLED'}
        return {'FINISHED'}


class KIN_OT_preset_import(bpy.types.Operator, ImportHelper):
    bl_idname = "kinetic.preset_import"
    bl_label = "Import Presets"
    bl_description = "Add the presets of a file to this scene"
    bl_options = {'REGISTER', 'UNDO'}
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        try:
            if os.path.getsize(self.filepath) > 2_000_000:
                raise ValueError("file is too large")
            with open(self.filepath, encoding="utf-8") as file:
                entries = presets.loads(file.read())
        except (OSError, ValueError, RecursionError) as error:
            self.report({'ERROR'}, f"Import failed: {error}")
            return {'CANCELLED'}
        for name, clips in entries:
            store(context.scene, name, clips)
        self.report({'INFO'}, f"Imported {len(entries)} presets")
        return {'FINISHED'}


def beat_frames(scene):
    return [int(b) for b in scene.kinetic.beats.split(",") if b]


def remove_markers(scene):
    for marker in [m for m in scene.timeline_markers if m.name.startswith("beat ") and not m.camera]:
        scene.timeline_markers.remove(marker)


class KIN_OT_beats_find(bpy.types.Operator):
    bl_idname = "kinetic.beats_find"
    bl_label = "Find Beats"
    bl_description = "Analyze the audio file and add a timeline marker on every beat"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene.kinetic.audio)

    def execute(self, context):
        scene = context.scene
        s = scene.kinetic
        path = bpy.path.abspath(s.audio)
        if not os.path.isfile(path):
            self.report({'ERROR'}, "Audio file not found")
            return {'CANCELLED'}
        try:
            found = beat.load(path, scene.render.fps / scene.render.fps_base, s.sensitivity, s.beat_gap)
        except Exception as error:  # the audio library raises its own error types
            self.report({'ERROR'}, f"Could not read the audio: {error}")
            return {'CANCELLED'}
        if not found:
            self.report({'WARNING'}, "No beats found. Try a lower sensitivity")
            return {'CANCELLED'}
        frames = [s.start + f for f in found]
        s.beats = ",".join(map(str, frames))
        remove_markers(scene)
        for number, frame in enumerate(frames, 1):
            scene.timeline_markers.new(f"beat {number}", frame=frame)
        self.report({'INFO'}, f"{len(frames)} beats found")
        return {'FINISHED'}


class KIN_OT_beats_clear(bpy.types.Operator):
    bl_idname = "kinetic.beats_clear"
    bl_label = "Clear Beats"
    bl_description = "Forget the beats and remove their markers"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        context.scene.kinetic.beats = ""
        context.scene.kinetic.on_beats = False
        remove_markers(context.scene)
        return {'FINISHED'}


class KIN_OT_beats_animate(bpy.types.Operator):
    bl_idname = "kinetic.beats_animate"
    bl_label = "React to Beats"
    bl_description = "Make the selected objects hit on every beat"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT' and bool(ops.targets(context)) and bool(context.scene.kinetic.beats)

    def execute(self, context):
        s = context.scene.kinetic
        frames = beat_frames(context.scene)
        usable = [o for o in ops.targets(context) if not engine.problem(o)]
        if not usable or not frames:
            self.report({'WARNING'}, "Nothing to animate")
            return {'CANCELLED'}
        first = frames[0]
        for place, obj in enumerate(ops.ordered(context, usable, s.order, s.seed)):
            # take turns: with groups above 1 each object only reacts to every n-th beat
            mine = [f - first for i, f in enumerate(frames) if i % s.beat_groups == place % s.beat_groups]
            if not mine:
                continue
            clip = {'kind': 'BEAT', 'preset': s.beat_move, 'start': first, 'beats': mine,
                    'duration': mine[-1] + s.beat_decay, 'decay': s.beat_decay, 'strength': s.beat_strength}
            kept = [] if s.replace else [c for c in engine.clips(obj) if c['kind'] != 'BEAT']
            engine.bake(obj, engine.base_of(obj), kept + [clip])
        if s.extend:
            context.scene.frame_end = max(context.scene.frame_end, engine.last_frame(usable))
        refresh(context)
        return {'FINISHED'}


class KIN_OT_select_animated(bpy.types.Operator):
    bl_idname = "kinetic.select_animated"
    bl_label = "Select Animated"
    bl_description = "Select every object that has Kinetic Studio animation"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT'

    def execute(self, context):
        for obj in context.view_layer.objects:
            obj.select_set(bool(obj.get(engine.KEY)) and obj.visible_get())
        return {'FINISHED'}


classes = (KIN_Preset, KIN_OT_edit_clip, KIN_OT_copy, KIN_OT_preset_save, KIN_OT_preset_apply,
           KIN_OT_preset_delete, KIN_OT_preset_export, KIN_OT_preset_import, KIN_OT_beats_find,
           KIN_OT_beats_clear, KIN_OT_beats_animate, KIN_OT_select_animated)
