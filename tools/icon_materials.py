"""The surfaces of the icon's scene (icon.py; one unit there is 100 pixels of the 256 pixel icon). Wood and metal are
photo scans from Poly Haven (CC0), 2k jpg, in the folder tex next to the script:
  https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/NAME/NAME_{diff,nor_gl,rough}_2k.jpg
  for NAME in rough_wood rusty_metal_04 rust_coarse_01"""
import os
import bpy

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    return m, n, m.node_tree.links, n["Principled BSDF"]


def scan(name, texture, scale=1, tint=(1, 1, 1), value=1, vary=0, saturation=1, bump=1, metallic=0, rough=(0, 1)):
    """a scanned surface; vary: how much lighter or darker each piece is than the next; rough: its roughness, squeezed into this range"""
    m, n, l, b = material(name)
    uv, size = n.new("ShaderNodeUVMap"), n.new("ShaderNodeMapping")
    size.inputs["Scale"].default_value = (scale, scale, 1)
    l.new(uv.outputs[0], size.inputs[0])
    pics = {}
    for kind in ("diff", "nor_gl", "rough"):
        t = pics[kind] = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(TEX, "%s_%s_2k.jpg" % (texture, kind)), check_existing=True)
        if kind != "diff":
            t.image.colorspace_settings.name = "Non-Color"
        l.new(size.outputs[0], t.inputs[0])
    hue, piece, light = n.new("ShaderNodeHueSaturation"), n.new("ShaderNodeObjectInfo"), n.new("ShaderNodeMapRange")
    light.inputs["To Min"].default_value, light.inputs["To Max"].default_value = value * (1 - vary), value * (1 + vary)
    hue.inputs["Saturation"].default_value = saturation
    mix = n.new("ShaderNodeMixRGB")
    mix.blend_type, mix.inputs[0].default_value, mix.inputs[2].default_value = "MULTIPLY", 1, (*tint, 1)
    normal, dull = n.new("ShaderNodeNormalMap"), n.new("ShaderNodeMapRange")
    normal.inputs["Strength"].default_value = bump
    dull.inputs["To Min"].default_value, dull.inputs["To Max"].default_value = rough
    l.new(piece.outputs["Random"], light.inputs[0])
    l.new(light.outputs[0], hue.inputs["Value"])
    l.new(pics["diff"].outputs[0], hue.inputs["Color"])
    l.new(hue.outputs[0], mix.inputs[1])
    l.new(mix.outputs[0], b.inputs["Base Color"])
    l.new(pics["nor_gl"].outputs[0], normal.inputs["Color"])
    l.new(normal.outputs[0], b.inputs["Normal"])
    l.new(pics["rough"].outputs[0], dull.inputs[0])
    l.new(dull.outputs[0], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = metallic
    return m


def plain(name, color, rough=.8, metal=0, glow=0):
    m, _n, _l, b = material(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if glow:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*color, 1), glow
    return m


def lit_glass(name, core, rim, strength):
    """a lamp's globe: almost white where you look into the flame, deep orange towards its edge"""
    m, n, l, b = material(name)
    look, mix = n.new("ShaderNodeLayerWeight"), n.new("ShaderNodeMixRGB")
    look.inputs["Blend"].default_value = .38
    mix.inputs[1].default_value, mix.inputs[2].default_value = (*core, 1), (*rim, 1)
    l.new(look.outputs["Facing"], mix.inputs[0])
    l.new(mix.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Roughness"].default_value = strength, .08
    b.inputs["Base Color"].default_value = (.2, .1, .03, 1)
    return m


def lamplight(name, centre, reach, core, rim, strength):
    """a lit room seen through a window: brightest at centre, fading over reach"""
    m, n, l, b = material(name)
    where, away = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeVectorMath")
    fade, mix = n.new("ShaderNodeMapRange"), n.new("ShaderNodeMixRGB")
    away.operation, away.inputs[1].default_value = "DISTANCE", tuple(centre)
    fade.inputs["From Max"].default_value = reach
    mix.inputs[1].default_value, mix.inputs[2].default_value = (*core, 1), (*rim, 1)
    l.new(where.outputs["Position"], away.inputs[0])
    l.new(away.outputs["Value"], fade.inputs[0])
    l.new(fade.outputs[0], mix.inputs[0])
    l.new(mix.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value, b.inputs["Base Color"].default_value = strength, (0, 0, 0, 1)
    return m


def pane(name):
    """window glass: you look through it, and it mirrors a little"""
    m, n, l, _b = material(name)
    clear, shine, mix = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeBsdfGlossy"), n.new("ShaderNodeMixShader")
    shine.inputs["Roughness"].default_value, mix.inputs[0].default_value = .02, .06
    l.new(clear.outputs[0], mix.inputs[1])
    l.new(shine.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def cloth(name, color):
    """thin cloth: the lamp behind it shines through"""
    m, n, l, _b = material(name)
    front, back, mix = n.new("ShaderNodeBsdfDiffuse"), n.new("ShaderNodeBsdfTranslucent"), n.new("ShaderNodeMixShader")
    front.inputs[0].default_value = back.inputs[0].default_value = (*color, 1)
    mix.inputs[0].default_value = .6
    l.new(front.outputs[0], mix.inputs[1])
    l.new(back.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    return m
