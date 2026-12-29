"""Captain's service uniform, modeled at one Blender unit per centimetre."""

from types import SimpleNamespace

from .geometry import ramp, swatch
from .pauldrons import pauldrons
from .sleeves import sleeves
from .tailoring import collar, tunic


def _pose_shoulder(garment):
    # Her right shoulder lifts and rolls in. Pin the throat, belt and wrists.
    for vertex in garment.data.vertices:
        x, y, z = vertex.co
        stop = 45 + 13 * ramp(-x, 16, 20)
        weight = ramp(-x, 6, 15) * ramp(-z, stop, 27)
        near = ramp(x, 11, 23) * ramp(-z, stop, 27)
        arm = ramp(x, 17, 22) * ramp(-z, 11, 16) * ramp(-z, 38, 22)
        twist = ramp(-z, 8, 22) * ramp(-z, 43, 26) * ramp(abs(x), 13, 4)
        vertex.co = (x + 2.96 * weight - 1.47*near - .98*arm - 1.67*twist,
                     y, z + 2.21 * weight + .39*near)
    garment.data.update()


def build():
    m = SimpleNamespace(
        navy=swatch("Cloth | Midnight twill", "303340", .82),
        graphite=swatch("Cloth | Graphite", "1b1f26", .73),
        edge=swatch("Cloth | Piping", "252830", .7),
        cream=swatch("Cloth | Linen", "dfd3c2", .84),
        red=swatch("Cloth | Oxblood", "992f23", .76),
        rank=swatch("Cloth | Vermilion", "a63a28", .78),
        russet=swatch("Cloth | Russet thread", "bf5945", .76),
        thread=swatch("Cloth | Slate thread", "545765", .72),
        light_thread=swatch("Cloth | Silk thread", "b9a692", .67),
        ceramic=swatch("Armor | Porcelain", "e7ddc9", .49, .08),
        gunmetal=swatch("Armor | Gunmetal", "403e3e", .37, .59),
        steel=swatch("Armor | Brushed steel", "9b958d", .41, .68),
        light=swatch("Lights | Ion", "8ff6ff", .24, emission=1.8),
    )
    collar(m)
    for piece in (tunic(m), sleeves(m), pauldrons(m)):
        _pose_shoulder(piece)
