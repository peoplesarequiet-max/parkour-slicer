"""Top-down render with the ceiling removed, to compare against the user's drawing."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import ps1, room
room.build_scene()
for n in ('Room',):
    me = bpy.data.objects[n].data
    idx = [i for i, m in enumerate(me.materials) if m.name in ('ceil', 'ceil2')]
    for p in me.polygons:
        if p.material_index in idx:
            p.hide = False
    import bmesh
    b = bmesh.new(); b.from_mesh(me)
    bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in idx], context='FACES')
    b.to_mesh(me); b.free()
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.modifiers.clear()
        for m in o.data.materials:                      # flat view: plain texture coords
            for nd in m.node_tree.nodes:
                if nd.type == 'ATTRIBUTE' and nd.attribute_name == 'auvw':
                    nd.attribute_name = 'none'
c = bpy.data.objects['BedCam']
c.data.type, c.data.ortho_scale, c.data.sensor_fit = 'ORTHO', 5.6, 'HORIZONTAL'
c.data.clip_end = 50
c.location, c.rotation_euler = (room.L / 2, room.W / 2, 8), (0, 0, 0)
bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 6
s = ps1.setup_render(4, 700, 380)
s.render.filepath = sys.argv[1]
bpy.ops.render.render(write_still=True)
