"""Render the Ownwork mascot poses. Run: Blender -b -P scripts/make_robot.py -- <outdir>

Writes one transparent PNG per pose; scripts/pack_robot.py joins them into site/assets/robot.webp.
"""
import math
import sys

import bpy

OUT = sys.argv[sys.argv.index('--') + 1]
# pose: (eye shift x, eye shift z, eye height, head tilt in degrees)
POSES = {'left': (-.13, 0, .15, 0), 'front': (0, 0, .15, 0), 'right': (.13, 0, .15, 0),
         'up': (0, .1, .15, 0), 'blink': (0, 0, .02, 0), 'happy': (0, .04, .06, -9)}
PAPER, INK, RED, GLOW = (.80, .73, .58), (.012, .010, .008), (.45, .022, .012), (1, .93, .78)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = scene.render.resolution_y = 256
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.eevee.taa_render_samples = 64
world = bpy.data.worlds.new('W')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (1, .96, .88, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = .35
scene.world = world


def material(name, color, rough=.4, emit=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    if emit:
        p.inputs['Emission Color'].default_value = (*color, 1)
        p.inputs['Emission Strength'].default_value = emit
    return m


def ball(name, mat, loc, scale, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=32, location=loc)
    o = bpy.context.object
    o.name, o.scale, o.parent = name, scale, parent
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o


paper, ink = material('Paper', PAPER, .32), material('Ink', INK, .18)
red, glow = material('Red', RED, .3), material('Glow', GLOW, .5, 3)

head = bpy.data.objects.new('Head', None)
scene.collection.objects.link(head)
ball('Body', paper, (0, 0, 0), (1, 1, 1), head)
VISOR = ((0, -.50, .14), (.80, .56, .48))
ball('Visor', ink, *VISOR, head)
for side in (-1, 1):
    ball('Ear', ink, (side * .98, 0, .1), (.09, .2, .2), head)
    ball('Foot', ink, (side * .42, -.1, -.98), (.3, .36, .13))
bpy.ops.mesh.primitive_cylinder_add(radius=.028, depth=.34, location=(0, 0, 1.12))
bpy.context.object.data.materials.append(ink)
bpy.context.object.parent = head
ball('Seal', red, (0, 0, 1.36), (.12, .12, .12), head)
eyes = [ball('Eye', glow, (0, 0, 0), (.075, .03, .15), head) for _ in range(2)]


def on_visor(x, z):
    (cx, cy, cz), (a, b, c) = VISOR
    return (x, cy - b * math.sqrt(1 - (x / a) ** 2 - ((z - cz) / c) ** 2) + .005, z)


bpy.ops.object.light_add(type='AREA', location=(-2.6, -3.4, 3.2))
key = bpy.context.object
key.data.energy, key.data.size = 170, 3.5
bpy.ops.object.light_add(type='AREA', location=(3, -1.5, .5))
fill = bpy.context.object
fill.data.energy, fill.data.size = 40, 4
bpy.ops.object.camera_add(location=(0, -6.2, .55))
camera = bpy.context.object
camera.data.lens = 78
scene.camera = camera
target = bpy.data.objects.new('Target', None)
target.location = (0, 0, .2)
scene.collection.objects.link(target)
for obj in (key, fill, camera):
    obj.constraints.new('TRACK_TO').target = target

for name, (dx, dz, height, tilt) in POSES.items():
    head.rotation_euler = (0, math.radians(tilt), dx * 1.6)
    for eye, side in zip(eyes, (-1, 1)):
        eye.location = on_visor(side * .27 + dx, .16 + dz)
        eye.scale.z = height
    scene.render.filepath = f'{OUT}/{name}.png'
    bpy.ops.render.render(write_still=True)
