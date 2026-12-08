# SPDX-License-Identifier: GPL-3.0-or-later
"""Splits a text object into one text object per character, keeping the layout."""
import bpy
from mathutils import Vector


def bounds(context, curve):
    """(min x, max x, max y) of a text curve in its own space, None if it draws nothing."""
    obj = bpy.data.objects.new("kinetic_measure", curve)
    context.scene.collection.objects.link(obj)
    context.view_layer.update()
    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    result = None
    if mesh and len(mesh.vertices):
        xs = [v.co.x for v in mesh.vertices]
        result = min(xs), max(xs), max(v.co.y for v in mesh.vertices)
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(obj)
    return result


def variant(curve, body, align_x=None, align_y=None):
    copy = curve.copy()
    copy.body = body
    if align_x:
        copy.align_x = align_x
    if align_y:
        copy.align_y = align_y
    return copy


def unsupported(obj):
    curve = obj.data
    if curve.follow_curve:
        return "Text on a curve cannot be split"
    if any(box.width > 0 or box.height > 0 for box in curve.text_boxes):
        return "Text boxes cannot be split"
    if curve.align_x in {'JUSTIFY', 'FLUSH'}:
        return "Justified text cannot be split"
    if not curve.body.strip():
        return "The text is empty"
    if len(curve.body) > 500:
        return "The text is longer than 500 characters"
    return None


def split(context, obj):
    """Returns (anchor empty, letters). The original text is hidden, not deleted."""
    curve = obj.data

    def measure(body, align_x=None, align_y=None):
        temp = variant(curve, body, align_x, align_y)
        result = bounds(context, temp)
        bpy.data.curves.remove(temp)
        return result

    lines = curve.body.split("\n")
    pitch = curve.size * curve.space_line
    full, top = measure(curve.body), measure(curve.body, align_y='TOP_BASELINE')
    shift_y = full[2] - top[2] if full and top else 0.0
    collection = obj.users_collection[0] if obj.users_collection else context.scene.collection
    anchor = bpy.data.objects.new(obj.name + " letters", None)
    anchor.empty_display_size = curve.size * 0.3
    collection.objects.link(anchor)
    anchor.parent = obj.parent
    anchor.matrix_parent_inverse = obj.matrix_parent_inverse.copy()
    anchor.rotation_mode = obj.rotation_mode
    for name in ("location", "rotation_euler", "rotation_quaternion", "scale",
                 "delta_location", "delta_rotation_euler", "delta_rotation_quaternion", "delta_scale"):
        setattr(anchor, name, getattr(obj, name))
    letters = []
    for row, line in enumerate(lines):
        if not line.strip():
            continue
        aligned = measure(line, align_y='TOP_BASELINE')
        left = measure(line, 'LEFT', 'TOP_BASELINE')
        shift_x = aligned[0] - left[0]
        for i, char in enumerate(line):
            if char.isspace():
                continue
            # centered letters get their pivot in the middle of the baseline
            alone = measure(char, 'CENTER', 'TOP_BASELINE')
            prefix = measure(line[:i + 1], 'LEFT', 'TOP_BASELINE')
            if not alone or not prefix:
                continue
            letter_curve = variant(curve, char, 'CENTER', 'TOP_BASELINE')
            letter_curve.name = f"{obj.name} {char}"
            letter = bpy.data.objects.new(f"{obj.name} {len(letters) + 1:03d} {char}", letter_curve)
            collection.objects.link(letter)
            letter.parent = anchor
            letter.location = Vector((shift_x + prefix[1] - alone[1], shift_y - row * pitch, 0))
            letters.append(letter)
    obj.hide_viewport = obj.hide_render = True
    return anchor, letters
