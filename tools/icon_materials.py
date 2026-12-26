"""The surfaces of the icon's scene (icon.py; one unit there is 100 pixels of the 256 pixel icon): weathered wood, rusty metal, plain colors."""
import bpy


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    return m, n, m.node_tree.links, n["Principled BSDF"]


def ramp(n, *stops):
    r = n.new("ShaderNodeValToRGB")
    while len(r.color_ramp.elements) < len(stops):
        r.color_ramp.elements.new(.5)
    for e, (p, c) in zip(r.color_ramp.elements, stops):
        e.position, e.color = p, (*c, 1)
    return r


def wood(name, dark, mid, light):
    m, n, l, b = material(name)
    uv, info = n.new("ShaderNodeUVMap"), n.new("ShaderNodeObjectInfo")
    grainmap = n.new("ShaderNodeMapping")
    grainmap.inputs["Scale"].default_value = (1, .045, 1)
    grain = n.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value, grain.inputs["Distortion"].default_value = 90, 5, .5
    stain = n.new("ShaderNodeTexNoise")
    stain.inputs["Scale"].default_value, stain.inputs["Detail"].default_value = 2.6, 6
    colors = ramp(n, (.3, dark), (.5, mid), (.72, light))
    stains = ramp(n, (.32, (.25, .22, .2)), (.62, (1, 1, 1)))
    mix = n.new("ShaderNodeMixRGB")
    mix.blend_type, mix.inputs[0].default_value = "MULTIPLY", .8
    hue = n.new("ShaderNodeHueSaturation")
    val = n.new("ShaderNodeMapRange")
    val.inputs["To Min"].default_value, val.inputs["To Max"].default_value = .55, 1.25
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .45, .008
    l.new(uv.outputs[0], grainmap.inputs[0])
    l.new(grainmap.outputs[0], grain.inputs["Vector"])
    l.new(uv.outputs[0], stain.inputs["Vector"])
    l.new(grain.outputs[0], colors.inputs[0])
    l.new(stain.outputs[0], stains.inputs[0])
    l.new(colors.outputs[0], mix.inputs[1])
    l.new(stains.outputs[0], mix.inputs[2])
    l.new(info.outputs["Random"], val.inputs[0])
    l.new(val.outputs[0], hue.inputs["Value"])
    l.new(mix.outputs[0], hue.inputs["Color"])
    l.new(hue.outputs[0], b.inputs["Base Color"])
    l.new(grain.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .88
    b.inputs["Specular IOR Level"].default_value = .2
    return m


def rusty(name, metal, amount):
    m, n, l, b = material(name)
    co = n.new("ShaderNodeTexCoord")
    noise, fine = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.4, 10
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 26, 8
    where = ramp(n, (amount - .08, (0, 0, 0)), (amount + .08, (1, 1, 1)))
    rust = ramp(n, (.3, (.09, .028, .012)), (.55, (.27, .09, .032)), (.75, (.42, .19, .08)))
    mix = n.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (*metal, 1)
    dull = n.new("ShaderNodeMapRange")
    dull.inputs["To Min"].default_value, dull.inputs["To Max"].default_value = .75, 0
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .4, .006
    for t in (noise, fine):
        l.new(co.outputs["Object"], t.inputs["Vector"])
    l.new(noise.outputs[0], where.inputs[0])
    l.new(fine.outputs[0], rust.inputs[0])
    l.new(where.outputs[0], mix.inputs[0])
    l.new(rust.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], b.inputs["Base Color"])
    l.new(where.outputs[0], dull.inputs[0])
    l.new(dull.outputs[0], b.inputs["Metallic"])
    l.new(fine.outputs[0], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .6
    return m


def plain(name, color, rough=.8, metal=0, glow=0):
    m, _n, _l, b = material(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if glow:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*color, 1), glow
    return m
