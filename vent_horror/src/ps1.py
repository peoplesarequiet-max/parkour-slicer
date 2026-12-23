"""PS1 look for Blender: vertex snapping, affine textures, nearest texels, 15-bit dither."""
import math
import bpy
import numpy as np

LOW_W, LOW_H, SCALE = 360, 640, 3      # internal render size; x3 = 1080x1920


# ---------------------------------------------------------------- textures
def image(name, rgb):
    """rgb: HxWx3 or HxWx4 float array in sRGB 0..1, row 0 = top."""
    a = np.clip(np.asarray(rgb, np.float32), 0, 1)
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones((h, w), np.float32)])
    # PS1 textures were palettised: crush to 5 bits per channel
    a[..., :3] = np.round(a[..., :3] * 31) / 31
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(a[::-1].ravel())
    img.pack()
    return img


# ---------------------------------------------------------------- materials
def material(name, img=None, color=(1, 1, 1), emit=0.0, cutout=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    tint = N.new('ShaderNodeRGB')
    tint.outputs[0].default_value = (*color, 1)
    shade = N.new('ShaderNodeAttribute')
    shade.attribute_name = 'shade'
    mul = N.new('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'
    L.new(tint.outputs[0], mul.inputs[0])
    L.new(shade.outputs['Color'], mul.inputs[1])
    col = mul.outputs[0]
    tex = None
    if img:
        # affine mapping: (u*w, v*w, w) interpolated, then divided back per pixel
        a = N.new('ShaderNodeAttribute')
        a.attribute_name = 'auvw'
        s = N.new('ShaderNodeSeparateXYZ')
        L.new(a.outputs['Vector'], s.inputs[0])
        c = N.new('ShaderNodeCombineXYZ')
        for i in (0, 1):
            d = N.new('ShaderNodeMath')
            d.operation = 'DIVIDE'
            L.new(s.outputs[i], d.inputs[0])
            L.new(s.outputs[2], d.inputs[1])
            L.new(d.outputs[0], c.inputs[i])
        tex = N.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Closest'
        L.new(c.outputs[0], tex.inputs[0])
        m2 = N.new('ShaderNodeVectorMath')
        m2.operation = 'MULTIPLY'
        L.new(col, m2.inputs[0])
        L.new(tex.outputs[0], m2.inputs[1])
        col = m2.outputs[0]
    if emit:
        b = N.new('ShaderNodeEmission')
        b.inputs['Strength'].default_value = emit
    else:
        b = N.new('ShaderNodeBsdfDiffuse')
    L.new(col, b.inputs['Color'])
    surf = b.outputs[0]
    if cutout and tex:
        t = N.new('ShaderNodeBsdfTransparent')
        mix = N.new('ShaderNodeMixShader')
        L.new(tex.outputs['Alpha'], mix.inputs[0])
        L.new(t.outputs[0], mix.inputs[1])
        L.new(surf, mix.inputs[2])
        surf = mix.outputs[0]
    L.new(surf, out.inputs['Surface'])
    return m


# ---------------------------------------------------------------- vertex snap (geometry nodes)
def snap_group(cam, vfov, grid_h=LOW_H):
    """Snap every vertex to the low-res pixel grid of `cam` and store affine UVs."""
    g = bpy.data.node_groups.new('PS1_Snap', 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')

    def math_(op, a, b=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    selfo = N.new('GeometryNodeSelfObject')
    oi = N.new('GeometryNodeObjectInfo')
    L.new(selfo.outputs[0], oi.inputs['Object'])
    ci = N.new('GeometryNodeObjectInfo')
    ci.inputs['Object'].default_value = cam
    inv_c = N.new('FunctionNodeInvertMatrix')
    L.new(ci.outputs['Transform'], inv_c.inputs[0])
    mv = N.new('FunctionNodeMatrixMultiply')
    L.new(inv_c.outputs[0], mv.inputs[0])
    L.new(oi.outputs['Transform'], mv.inputs[1])
    mv_inv = N.new('FunctionNodeInvertMatrix')
    L.new(mv.outputs[0], mv_inv.inputs[0])
    pos = N.new('GeometryNodeInputPosition')
    tp = N.new('FunctionNodeTransformPoint')
    L.new(pos.outputs[0], tp.inputs[0])
    L.new(mv.outputs[0], tp.inputs[1])
    s = N.new('ShaderNodeSeparateXYZ')
    L.new(tp.outputs[0], s.inputs[0])
    depth = math_('MULTIPLY', s.outputs[2], -1.0)
    w = math_('MAXIMUM', depth, 0.2)

    # affine UV attribute
    uv = N.new('GeometryNodeInputNamedAttribute')
    uv.data_type = 'FLOAT_VECTOR'
    uv.inputs['Name'].default_value = 'UVMap'
    su = N.new('ShaderNodeSeparateXYZ')
    L.new(uv.outputs['Attribute'], su.inputs[0])
    cu = N.new('ShaderNodeCombineXYZ')
    L.new(math_('MULTIPLY', su.outputs[0], w), cu.inputs[0])
    L.new(math_('MULTIPLY', su.outputs[1], w), cu.inputs[1])
    L.new(w, cu.inputs[2])
    st = N.new('GeometryNodeStoreNamedAttribute')
    st.data_type, st.domain = 'FLOAT_VECTOR', 'CORNER'
    st.inputs['Name'].default_value = 'auvw'
    L.new(gi.outputs[0], st.inputs['Geometry'])
    L.new(cu.outputs[0], st.inputs['Value'])

    # snap x,y in screen space
    k = (grid_h / 2) / math.tan(vfov / 2)
    cp = N.new('ShaderNodeCombineXYZ')
    for i in (0, 1):
        q = math_('ROUND', math_('MULTIPLY', math_('DIVIDE', s.outputs[i], w), k))
        L.new(math_('MULTIPLY', math_('DIVIDE', q, k), w), cp.inputs[i])
    L.new(s.outputs[2], cp.inputs[2])
    back = N.new('FunctionNodeTransformPoint')
    L.new(cp.outputs[0], back.inputs[0])
    L.new(mv_inv.outputs[0], back.inputs[1])
    sp = N.new('GeometryNodeSetPosition')
    L.new(st.outputs[0], sp.inputs['Geometry'])
    L.new(back.outputs[0], sp.inputs['Position'])
    cmp = N.new('FunctionNodeCompare')
    cmp.data_type, cmp.operation = 'FLOAT', 'GREATER_THAN'
    L.new(depth, cmp.inputs[0])
    cmp.inputs[1].default_value = 0.25
    L.new(cmp.outputs[0], sp.inputs['Selection'])
    L.new(sp.outputs[0], go.inputs[0])
    return g


def add_snap(group):
    for o in bpy.data.objects:
        if o.type == 'MESH' and 'PS1' not in o.modifiers:
            o.modifiers.new('PS1', 'NODES').node_group = group


# ---------------------------------------------------------------- render + post
def setup_render(samples=16, w=LOW_W, h=LOW_H):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.fps = 30
    s.render.filter_size = 0.01             # hard, aliased polygon edges
    s.eevee.taa_render_samples = samples
    s.eevee.use_raytracing = False
    s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    return s


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.47


def ps1_post(rgb, exposure=1.0, vignette=0.35, scale=SCALE):
    """HxWx3 uint8 low-res frame -> dithered 15-bit frame, scaled up by whole pixels."""
    a = rgb.astype(np.float32) / 255 * exposure
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    r = np.hypot((x / w - .5) * 1.1, (y / h - .5) * 1.0) / .72
    a *= (1 - vignette * np.clip(r, 0, 1) ** 2.2)[..., None]
    d = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    a = np.clip(np.round(a * 31 + d) / 31, 0, 1)
    return np.kron((a * 255).astype(np.uint8), np.ones((scale, scale, 1), np.uint8))
