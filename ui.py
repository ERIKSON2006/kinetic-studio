# SPDX-License-Identifier: GPL-3.0-or-later
import math

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty

from . import engine, layout, motion, ops


def items(table):
    return tuple((key, value if isinstance(value, str) else value[0], "") for key, value in table.items())


class KIN_Settings(bpy.types.PropertyGroup):
    shape: EnumProperty(name="Shape", items=layout.SHAPES)
    spacing: FloatProperty(name="Spacing", default=3, min=0.01, max=10000, subtype='DISTANCE')
    columns: IntProperty(name="Columns", description="0 is automatic", default=0, min=0, max=1000)
    hold: IntProperty(name="Hold", description="Frames an object stays", default=24, min=0, max=5000)
    overlap: IntProperty(name="Overlap", description="Frames the next object starts early", default=0, min=0,
                         max=5000)
    keep_last: BoolProperty(name="Keep Last", description="The last object stays", default=True)
    kind: EnumProperty(name="Type", items=(('IN', "In", "Objects appear"), ('OUT', "Out", "Objects leave"),
                                           ('LOOP', "Loop", "Repeating motion")))
    entrance: EnumProperty(name="Preset", items=items(motion.ENTRANCES))
    loop: EnumProperty(name="Preset", items=items(motion.LOOPS))
    easing: EnumProperty(name="Easing", items=(('AUTO', "Preset Default", ""),) + items(motion.EASINGS))
    start: IntProperty(name="Start Frame", default=1, min=0)
    duration: IntProperty(name="Duration", description="Frames", default=24, min=2, max=2000)
    period: IntProperty(name="Loop Length", description="Frames of one repetition", default=48, min=4, max=2000)
    repeats: IntProperty(name="Repeats", default=3, min=1, max=100)
    stagger: IntProperty(name="Stagger", description="Frames between two objects", default=3, min=0, max=500)
    order: EnumProperty(name="Order", items=ops.ORDERS, default='X')
    distance: FloatProperty(name="Distance", default=3, min=0, max=10000, subtype='DISTANCE')
    angle: FloatProperty(name="Angle", default=math.radians(90), min=0, max=math.tau, subtype='ANGLE')
    turns: FloatProperty(name="Turns", default=1, min=-20, max=20)
    axis: EnumProperty(name="Slide From", items=tuple((k, k, "") for k in motion.AXES), default='-X')
    seed: IntProperty(name="Seed", description="Changes random order and random motion", default=1, min=0,
                      max=100000)
    replace: BoolProperty(name="Replace Existing", description="Remove earlier clips instead of adding to them")
    extend: BoolProperty(name="Extend Scene End", default=True,
                         description="Make the scene longer if the animation needs it")
    shift: IntProperty(name="Shift By", description="Frames", default=10, min=1, max=1000)
    move: EnumProperty(name="Move", items=items(motion.CAMERAS))
    target: PointerProperty(name="Target", type=bpy.types.Object, description="Empty uses the 3D cursor")
    camera_start: IntProperty(name="Start Frame", default=1, min=0)
    camera_duration: IntProperty(name="Duration", description="Frames", default=96, min=4, max=5000)
    camera_easing: EnumProperty(name="Easing", items=items(motion.EASINGS), default='SMOOTH')
    orbit: FloatProperty(name="Orbit Angle", default=math.radians(90), min=-math.tau * 4, max=math.tau * 4,
                         subtype='ANGLE')
    dolly: FloatProperty(name="Dolly Amount", description="Share of the way to the target, negative moves away",
                         default=0.4, min=-10, max=0.95)
    crane: FloatProperty(name="Crane Height", default=3, min=-1000, max=1000, subtype='DISTANCE')
    shake: FloatProperty(name="Shake Strength", default=1, min=0, max=20)
    fade: BoolProperty(name="Fade", description="Fade materials in or out. Uses copies, your materials stay unchanged")
    variation: FloatProperty(name="Variation", description="Random spread of distance and angle", default=0,
                             min=0, max=1, subtype='FACTOR')
    jitter: IntProperty(name="Random Delay", description="Extra frames, random per object", default=0, min=0,
                        max=500)
    reverse: BoolProperty(name="Reverse Order")
    preset_name: StringProperty(name="Name")
    audio: StringProperty(name="Audio", subtype='FILE_PATH', description="WAV, MP3, FLAC or OGG file")
    sensitivity: FloatProperty(name="Sensitivity", description="Lower finds more beats", default=1.5, min=0.5,
                               max=6)
    beat_gap: IntProperty(name="Minimum Gap", description="Frames between two beats", default=6, min=1, max=200)
    beats: StringProperty(options={'HIDDEN'})
    on_beats: BoolProperty(name="Stagger on Beats", description="Presets and recipes start each object on a beat")
    beat_move: EnumProperty(name="Hit", items=items(motion.BEATS))
    beat_strength: FloatProperty(name="Strength", default=1, min=0.05, max=10)
    beat_decay: IntProperty(name="Decay", description="Frames until a hit fades out", default=10, min=2, max=200)
    beat_groups: IntProperty(name="Take Turns", description="Split objects into groups that alternate",
                             default=1, min=1, max=16)


class Panel:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Kinetic"


def split_layout(layout):
    layout.use_property_split = True
    layout.use_property_decorate = False
    return layout.column()


class KIN_PT_recipes(Panel, bpy.types.Panel):
    bl_idname = "KIN_PT_recipes"
    bl_label = "Quick Recipes"
    bl_order = 0

    def draw(self, context):
        grid = self.layout.grid_flow(columns=2, even_columns=True, align=True, row_major=True)
        for key, value in ops.RECIPES.items():
            grid.operator("kinetic.recipe", text=value[0]).recipe = key
        row = self.layout.row(align=True)
        row.operator("kinetic.play", icon='PLAY')
        row.operator("kinetic.remove", text="Remove", icon='TRASH')


class KIN_PT_animate(Panel, bpy.types.Panel):
    bl_idname = "KIN_PT_animate"
    bl_label = "Animate"
    bl_order = 1

    def draw(self, context):
        layout = self.layout
        s = context.scene.kinetic
        layout.row().prop(s, "kind", expand=True)
        column = split_layout(layout)
        if s.kind == 'LOOP':
            names, preset = ("loop", "period", "repeats"), s.loop
        else:
            names, preset = ("entrance", "easing", "duration"), s.entrance
        for name in names:
            column.prop(s, name)
        if preset in {'SLIDE', 'DROP', 'RISE', 'FLY', 'SPIRAL', 'FLOAT', 'WIGGLE', 'CIRCLE', 'HOP', 'ROLL', 'WHIP',
                      'GLITCH', 'SINK', 'CORKSCREW', 'HINGE', 'ARC', 'ZIGZAG', 'SHAKE', 'EIGHT', 'SWAY', 'BREATHE',
                      'ELEVATOR', 'BALLOON', 'SWOOP', 'METEOR', 'BOOMERANG', 'DOOR', 'DRILL', 'STAMP', 'SNAKE',
                      'FLOATSPIN', 'ORBIT3D'}:
            column.prop(s, "distance")
        if preset == 'SLIDE':
            column.prop(s, "axis")
        if preset in {'FLIP', 'SWING', 'WIGGLE', 'PENDULUM', 'WOBBLE', 'WHIP', 'HINGE', 'ARC', 'SWAY', 'NOD',
                      'VIBRATE', 'SWOOP', 'DOOR', 'STAMP', 'BLINDS', 'METRONOME', 'TWISTLOOP'}:
            column.prop(s, "angle")
        if preset in {'SPIN', 'SPIRAL', 'ROLL', 'CORKSCREW', 'DRILL', 'PINWHEEL'}:
            column.prop(s, "turns")
        if s.kind != 'LOOP':
            column.prop(s, "fade")
        column.prop(s, "variation")
        layout.operator("kinetic.animate", icon='ANIM')


class KIN_PT_timing(Panel, bpy.types.Panel):
    bl_idname = "KIN_PT_timing"
    bl_label = "Timing and Order"
    bl_order = 2

    def draw(self, context):
        layout = self.layout
        s = context.scene.kinetic
        column = split_layout(layout)
        for name in ("start", "stagger", "order", "reverse", "jitter", "seed", "replace", "extend", "shift"):
            column.prop(s, name)
        row = layout.row(align=True)
        row.operator("kinetic.shift", text="Earlier", icon='TRIA_LEFT').direction = -1
        row.operator("kinetic.shift", text="Later", icon='TRIA_RIGHT').direction = 1
        layout.operator("kinetic.fit", icon='PREVIEW_RANGE')
        layout.operator("kinetic.select_animated", icon='RESTRICT_SELECT_OFF')


class KIN_PT_clips(Panel, bpy.types.Panel):
    bl_idname = "KIN_PT_clips"
    bl_label = "Clips of Active Object"
    bl_order = 3

    def draw(self, context):
        layout = self.layout
        obj = context.active_object
        found = engine.clips(obj) if obj else []
        if not found:
            layout.label(text="No clips")
        tables = {'CAM': motion.CAMERAS, 'LOOP': motion.LOOPS, 'BEAT': motion.BEATS, 'GATE': {'TURN': "Visible"}}
        for i, clip in enumerate(found):
            value = tables.get(clip['kind'], motion.ENTRANCES)[clip['preset']]
            name = value if isinstance(value, str) else value[0]
            first, last = motion.span(clip)
            row = layout.row(align=True)
            row.label(text=f"{clip['kind'].title()}: {name}, {first} to {last}")
            if clip['kind'] in ('IN', 'OUT', 'LOOP'):
                row.operator("kinetic.edit_clip", text="", icon='GREASEPENCIL').index = i
            row.operator("kinetic.remove_clip", text="", icon='X').index = i
        if found:
            layout.operator("kinetic.copy_clips", icon='PASTEDOWN')


class KIN_PT_text(Panel, bpy.types.Panel):
    bl_idname = "KIN_PT_text"
    bl_label = "Text"
    bl_order = 4
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        self.layout.label(text="Select a text object, split, animate")
        self.layout.operator("kinetic.split_text", icon='FONT_DATA')


class KIN_PT_camera(Panel, bpy.types.Panel):
    bl_idname = "KIN_PT_camera"
    bl_label = "Camera Moves"
    bl_order = 5
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        s = context.scene.kinetic
        column = split_layout(layout)
        for name in ("move", "target", "camera_start", "camera_duration"):
            column.prop(s, name)
        if s.move != 'SHAKE':
            column.prop(s, "camera_easing")
        used = {'ORBIT': ("orbit",), 'DOLLY': ("dolly",), 'CRANE': ("crane",), 'SHAKE': ("shake",),
                'PAN': ("orbit",), 'TILT': ("orbit",), 'ROLL': ("orbit",), 'TRUCK': ("crane",),
                'PEDESTAL': ("crane",), 'HELIX': ("orbit", "dolly", "crane")}
        for name in used[s.move]:
            if name == "crane" and s.move in ('TRUCK', 'PEDESTAL'):
                column.prop(s, name, text="Distance")
            elif name == "orbit" and s.move != 'ORBIT':
                column.prop(s, name, text="Angle")
            else:
                column.prop(s, name)
        cam = ops.camera_of(context)
        layout.label(text=f"Camera: {cam.name}" if cam else "No camera in this scene", icon='CAMERA_DATA')
        layout.operator("kinetic.camera", icon='CON_CAMERASOLVER')


class KIN_PT_presets(Panel, bpy.types.Panel):
    bl_idname = "KIN_PT_presets"
    bl_label = "My Presets"
    bl_order = 6
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        layout.prop(context.scene.kinetic, "preset_name")
        layout.operator("kinetic.preset_save", icon='ADD')
        for i, item in enumerate(context.scene.kinetic_presets):
            row = layout.row(align=True)
            row.operator("kinetic.preset_apply", text=item.name).index = i
            row.operator("kinetic.preset_delete", text="", icon='X').index = i
        row = layout.row(align=True)
        row.operator("kinetic.preset_import", text="Import", icon='IMPORT')
        row.operator("kinetic.preset_export", text="Export", icon='EXPORT')


class KIN_PT_beats(Panel, bpy.types.Panel):
    bl_idname = "KIN_PT_beats"
    bl_label = "Music Beats"
    bl_order = 7
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        s = context.scene.kinetic
        column = split_layout(layout)
        for name in ("audio", "sensitivity", "beat_gap"):
            column.prop(s, name)
        layout.operator("kinetic.beats_find", icon='SOUND')
        found = len([b for b in s.beats.split(",") if b])
        layout.label(text=f"{found} beats found" if found else "No beats yet")
        column = split_layout(layout)
        for name in ("on_beats", "beat_move", "beat_strength", "beat_decay", "beat_groups"):
            column.prop(s, name)
        layout.operator("kinetic.beats_animate", icon='ANIM')
        layout.operator("kinetic.beats_clear", icon='X')


classes = (KIN_Settings, KIN_PT_recipes, KIN_PT_animate, KIN_PT_timing, KIN_PT_clips, KIN_PT_text, KIN_PT_camera,
           KIN_PT_presets, KIN_PT_beats)
