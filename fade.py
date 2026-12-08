# SPDX-License-Identifier: GPL-3.0-or-later
"""Fading: object level material copies whose transparency follows a custom property. Originals stay untouched."""
import bpy

PROP = "kinetic_fade"
PATH = '["kinetic_fade"]'
MARK = "kinetic_fade_copy"


class KIN_Slot(bpy.types.PropertyGroup):
    link: bpy.props.StringProperty()
    material: bpy.props.PointerProperty(type=bpy.types.Material)


def output_of(material):
    if not material or not material.node_tree:
        return None
    output = material.node_tree.get_output_node('ALL')
    return output if output and output.inputs["Surface"].is_linked else None


def can_fade(obj):
    return any(output_of(slot.material) for slot in obj.material_slots)


def active(obj):
    return len(obj.kinetic_slots) > 0


def faded_copy(material):
    for found in bpy.data.materials:
        if found.get(MARK) and found.kinetic_source == material:
            return found
    copy = material.copy()
    copy.name = material.name + " fade"
    copy[MARK] = True
    copy.kinetic_source = material
    tree = copy.node_tree
    output = output_of(copy)
    surface = output.inputs["Surface"].links[0].from_socket
    clear, mix, attribute = (tree.nodes.new(t) for t in (
        "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeAttribute"))
    attribute.attribute_type = 'OBJECT'
    attribute.attribute_name = PROP
    tree.links.new(attribute.outputs["Fac"], mix.inputs[0])
    tree.links.new(clear.outputs[0], mix.inputs[1])
    tree.links.new(surface, mix.inputs[2])
    tree.links.new(mix.outputs[0], output.inputs["Surface"])
    return copy


def apply(obj):
    if active(obj) or not can_fade(obj):
        return
    obj[PROP] = 1.0
    for slot in obj.material_slots:
        item = obj.kinetic_slots.add()
        item.link = slot.link
        usable = output_of(slot.material) is not None
        original = slot.material
        slot.link = 'OBJECT'  # object level, so shared mesh data keeps its materials
        item.material = slot.material
        if usable:
            slot.material = faded_copy(original)
        else:
            slot.material = original


def restore(obj):
    if not active(obj):
        return
    used = []
    for slot, item in zip(obj.material_slots, obj.kinetic_slots):
        if slot.link == 'OBJECT':
            if slot.material and slot.material.get(MARK):
                used.append(slot.material)
            slot.material = item.material
            slot.link = item.link
    obj.kinetic_slots.clear()
    if PROP in obj:
        del obj[PROP]
    for material in set(used):
        if not material.users:
            bpy.data.materials.remove(material)


def register_properties():
    bpy.types.Object.kinetic_slots = bpy.props.CollectionProperty(type=KIN_Slot)
    bpy.types.Material.kinetic_source = bpy.props.PointerProperty(type=bpy.types.Material)


def unregister_properties():
    del bpy.types.Object.kinetic_slots, bpy.types.Material.kinetic_source
