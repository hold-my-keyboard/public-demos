"""Centimetre-scale pattern cutting, lofts and swept thread."""

from bisect import bisect_right
from math import cos, exp, sin, tau

import bpy
from mathutils import Vector


def bell(x, radius):
    return exp(-(x / radius) ** 2)


def ramp(x, lo, hi):
    t = min(1, max(0, (x - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


def profile(stations):
    """Cubic interpolation through measurements on an uneven cutting grid."""
    distances = [s[0] for s in stations]
    values = [Vector(s[1:]) for s in stations]
    slopes = []
    for i in range(len(values)):
        a, b = max(0, i - 1), min(len(values) - 1, i + 1)
        slopes.append((values[b] - values[a]) / (distances[b] - distances[a]))

    def sample(x):
        i = max(0, min(len(values) - 2, bisect_right(distances, x) - 1))
        step = distances[i + 1] - distances[i]
        t = (x - distances[i]) / step
        return (values[i].lerp(values[i + 1], t * t * (3 - 2 * t))
                + (slopes[i] * (1 - t) - slopes[i + 1] * t) * (t * (1 - t) * step))

    return sample


def swatch(name, hex_color, roughness, metal=0, emission=0):
    color = tuple((int(hex_color[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    material.diffuse_color = color
    shader = material.node_tree.nodes.get("Principled BSDF")
    ports = shader.inputs
    ports['Roughness'].default_value = roughness
    ports['Metallic'].default_value = metal
    if emission:
        ports['Emission Color'].default_value = color
        ports['Emission Strength'].default_value = emission
    tint = material.node_tree.nodes.new('ShaderNodeVertexColor')
    tint.layer_name = "Dye"
    tint.location = (-450, 320)
    material.node_tree.links.new(tint.outputs['Color'], ports['Base Color'])
    if name.startswith("Cloth | "):
        # Use centimetre-scaled grain so collar, jacket and trousers share
        # a thread density in Cycles. The viewer supplies its own weave.
        tree = material.node_tree
        coord = tree.nodes.new('ShaderNodeTexCoord')
        noise = tree.nodes.new('ShaderNodeTexNoise')
        bump = tree.nodes.new('ShaderNodeBump')
        coord.location, noise.location, bump.location = (-950, 0), (-720, 0), (-450, 0)
        noise.inputs['Scale'].default_value = 15
        noise.inputs['Detail'].default_value = 2.3
        noise.inputs['Roughness'].default_value = .62
        bump.inputs['Strength'].default_value = .42
        bump.inputs['Distance'].default_value = .034
        tree.links.new(coord.outputs['Object'], noise.inputs['Vector'])
        tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'], ports['Normal'])
    return material


def steps(start, end, count):
    return [start + (end - start) * (i / count) for i in range(count + 1)]


class Piece:
    """Group disconnected details by garment component, with a single dye layer."""

    def __init__(self, title):
        self.title = title
        self.points = []
        self.faces = []
        self.colors = []
        self.slots = []
        self.index = []
        self.smooth = []

    def panel(self, rows, material, wrap=False, reverse=False, flat=False,
              shade=None, ends=False, closed=False):
        base = len(self.points)
        n = len(rows[0])
        color = tuple(material.diffuse_color)
        if material not in self.slots:
            self.slots.append(material)
        slot = self.slots.index(material)

        def add(indices, smooth):
            self.faces.append(indices[::-1] if reverse else indices)
            self.index.append(slot)
            self.smooth.append(smooth)

        for i, row in enumerate(rows):
            self.points.extend(row)
            if shade is None:
                self.colors.extend([color] * n)
            else:
                for j in range(n):
                    occlusion = shade[i][j]
                    self.colors.append(tuple(v * occlusion for v in color[:3]) + (1,))
            if i == 0 and not closed:
                continue
            a = base + ((i - 1) % len(rows)) * n
            b = base + i * n
            for j in range(n if wrap else n - 1):
                k = (j + 1) % n
                add((a + j, b + j, b + k, a + k), not flat)
        if ends:
            add(tuple(range(base, base + n)), False)
            last = base + n * len(rows) - 1
            add(tuple(range(last, last - n, -1)), False)

    def cord(self, line, material, radius, sides=5, closed=False):
        rows = []
        axis = None
        for i, p in enumerate(line):
            a = line[i - 1] if i or closed else p
            b = line[(i + 1) % len(line)] if i < len(line) - 1 or closed else p
            direction = (b - a).normalized()
            if axis is None:
                axis = direction.orthogonal().normalized()
            side = axis.cross(direction).normalized()
            axis = direction.cross(side)
            rows.append([p + radius * (axis * cos(tau * j / sides) + side * sin(tau * j / sides))
                         for j in range(sides)])
        self.panel(rows, material, wrap=True, closed=closed)

    def stitches(self, line, material, pitch=.43, radius=.013):
        travel = 0
        cursor = .05
        for a, b in zip(line, line[1:]):
            span = (b - a).length
            while cursor < travel + span:
                start = (cursor - travel) / span
                self.cord([a.lerp(b, start), a.lerp(b, start + pitch * .61 / span)],
                          material, radius, sides=3)
                cursor += pitch
            travel += span

    def finish(self):
        mesh = bpy.data.meshes.new(self.title)
        mesh.from_pydata(self.points, [], self.faces)
        for slot in self.slots:
            mesh.materials.append(slot)
        mesh.polygons.foreach_set('material_index', self.index)
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        dye = mesh.color_attributes.new("Dye", 'FLOAT_COLOR', 'POINT')
        dye.data.foreach_set('color', [v for rgba in self.colors for v in rgba])
        mesh.update()
        obj = bpy.data.objects.new(self.title, mesh)
        bpy.context.collection.objects.link(obj)
        return obj
