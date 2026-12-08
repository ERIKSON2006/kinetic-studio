# SPDX-License-Identifier: GPL-3.0-or-later
"""Kinetic Studio: motion design presets for objects, text, cameras and music."""
import bpy

from . import beat, engine, extra, fade, layout, motion, ops, presets, text, tools, ui

classes = (fade.KIN_Slot,) + ui.classes[:1] + ops.classes + tools.classes + ui.classes[1:] + layout.classes


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.kinetic = bpy.props.PointerProperty(type=ui.KIN_Settings)
    bpy.types.Scene.kinetic_presets = bpy.props.CollectionProperty(type=tools.KIN_Preset)
    fade.register_properties()


def unregister():
    fade.unregister_properties()
    del bpy.types.Scene.kinetic, bpy.types.Scene.kinetic_presets
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
