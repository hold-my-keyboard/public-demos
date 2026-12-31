"""Front luggage bay, its lid mechanics and the fitted leather case."""
import numpy as np

from kernel.curves import Outline, path, rounded, smoothstep
from kernel.mesh import Mesh, grid, hem, join, trim, vertex_normals
from kernel.solids import box, cap, extrude, lathe, place, rotation, rounded_rect, sweep, tube
from shape.envelope import Envelope
from shape.fields import above, behind, inboard

from .kit import Caster, bolt, emblem, scatter
from .surfaces import box_uv

# Mouth of the luggage bay in plan, as (x, y).
MOUTH = [(-262, -548), (262, -548), (372, -330), (430, -176), (-430, -176), (-372, -330)]
FLOOR = 432.0


def lid(car, shell):
    pivot = (0, 132, 838)
    car.joint('Bonnet', pivot=pivot, axis=(-1, 0, 0), kind='hinge', travel=(0, 47), label='Bonnet', explode=(0, -120, 620))
    skin = shell.bonnet()
    # Inner pressing: follows the skin, with stiffening swages and a folded border.
    v = skin.v
    x, y = np.abs(v[:, 0]), v[:, 1]
    depth = 15 + 9 * smoothstep(np.sin(x / 34 + y / 120), .1, .7) * smoothstep(y, -640, -520) * (1 - smoothstep(y, -150, -60)) \
        * (1 - smoothstep(x, 330, 420))
    inner = Mesh(v - skin.n * depth[:, None], skin.f)
    inner = Mesh(inner.v, inner.f, vertex_normals(inner.v, inner.f)).flip()
    if (inner.n * skin.n).sum() > 0:
        inner = inner.flip()
    car.add('Bonnet | Inner', inner, 'Trim | Black', 'Bonnet')
    cast = Caster(inner)
    latch, _ = cast.nearest([(0, -640, 560)])
    hook = sweep(path([(-15, 0, 0), (-15, 0, -30), (15, 0, -30), (15, 0, 0)], n=24, smooth=False), rounded_rect(5, 5, 2, 3))
    car.add('Bonnet | Striker', hook.move(latch[0]), 'Metal | Steel', 'Bonnet')
    p, n = cast.nearest([(0, -330, 780)])
    car.add('Bonnet | Badge', place(emblem(58, 2, .4), p[0] - [0, 0, 2.5], (0, -.25, -1), (0, 1, 0)), 'Metal | Satin', 'Bonnet')
    for side, sx in (('L', 1), ('R', -1)):
        curve = path([(sx * 520, 128, 806), (sx * 522, 60, 800), (sx * 512, -60, 790), (sx * 470, -170, 776)], n=24)
        arm = sweep(curve, rounded_rect(9, 30, 3, 3), up=(0, 0, 1))
        pin = lathe([(-16, 0), (-16, 11), (16, 11), (16, 0)], 20, 'x').move((sx * 520, 128, 806))
        car.add('Bonnet | Hinge.' + side, join([arm, pin]), 'Metal | Cast', 'Bonnet')


def bay(car, shell):
    """Moulded deck around the bay, sunk below the lid, and the lined tub itself."""
    sheet = shell.cut('hood', (inboard, 5), (above(470), 0), (behind(-740), 0))
    v = sheet.v - sheet.n * 40
    whole = Envelope.whole(sheet.copy(v=v, n=vertex_normals(v, sheet.f) if vertex_normals(v, sheet.f)[:, 2].mean() > 0
                                      else -vertex_normals(v, sheet.f)))
    ring = Outline(rounded(MOUTH, 46))
    moulding = trim(whole, lambda m: -ring(m.v[:, :2])[0], 0, 1, 12)
    car.add('Luggage bay | Moulding', join([moulding, hem(moulding, 3, 12, where=lambda p: np.abs(ring(p[:, :2])[0]) < 3)]), 'Trim | Black')
    edge = path(ring.p, n=150, closed=True, smooth=False)
    top, _ = Caster(whole).from_above(edge)
    c = np.array([0, -350, 0.0])
    inset = lambda k, z: np.column_stack([(c[:2] + (edge - c[:2]) * k), np.broadcast_to(z, len(edge))])
    rows = [top - [0, 0, 6], inset(.985, top[:, 2] - 30), inset(.93, (top[:, 2] + FLOOR) / 2), inset(.875, FLOOR + 26.0),
            inset(.845, FLOOR + 6.0), inset(.80, FLOOR)]
    walls = grid(np.array(rows), wrap_u=True)
    walls = walls if ((walls.v - [0, -350, 600]) * walls.n)[:, :2].sum() < 0 else walls.flip()
    floor = cap(rows[-1], (0, 0, 1))
    car.add('Luggage bay | Lining', box_uv(join([walls, floor]), 62), 'Carpet')
    seal = np.column_stack([edge, top[:, 2] + 5])
    car.add('Luggage bay | Seal', tube(c * [1, 1, 0] + (seal - c * [1, 1, 0]) * [1.03, 1.03, 1], 7, 10, closed=True), 'Rubber | Seal')
    plate = extrude(rounded_rect(118, 60, 7), 7, 2, holes=[rounded_rect(40, 13, 4)])
    p, n = Caster(whole).from_above([(0, -596)])
    car.add('Luggage bay | Catch', place(plate, p[0], n[0], (0, 1, 0)), 'Metal | Satin')
    car.add('Luggage bay | Catch screws', place(scatter(bolt(5, 3), [(-46, 0, 7), (46, 0, 7)], [(0, 0, 1)] * 2, (0, 1, 0)), p[0], n[0], (0, 1, 0)), 'Metal | Steel')

    # Service caps under the lid, ahead of the screen.
    for k, (x, r, tint) in enumerate(((-300, 32, 'Trim | Black'), (-214, 26, 'Metal | Satin'), (300, 34, 'Trim | Black'))):
        p, n = Caster(whole).from_above([(x, -104)])
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        knurl = r * (1 - .05 * (np.sin(a * 12) > .3))
        rings = [np.column_stack([np.cos(a) * knurl * s, np.sin(a) * knurl * s, np.full(48, z)]) for s, z in ((1.12, -4), (1.12, 4), (1, 5), (1, 22), (.93, 26), (.5, 27), (.02, 27))]
        g = grid(np.array(rings), wrap_u=True)
        g = g if g.n[:, 2].mean() > 0 else g.flip()
        car.add(f'Luggage bay | Service cap {k + 1}', place(g, p[0], n[0]), tint)


def luggage(car):
    """Fitted weekender: stitched leather body, straps, buckles and two handles."""
    c = np.array([0, -334, FLOOR + 112.0])
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    rows = []
    for t in np.linspace(-1, 1, 34):
        squash = (1 - np.abs(t) ** 5) ** .22 if abs(t) < 1 else .42
        w, d = 246 * squash, 128 * squash
        z = 104 * t
        ring = np.column_stack([w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .52, d * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .60, np.full(96, z)])
        # Slacker in the middle of the lid, tighter at the corners.
        ring[:, 2] += (6 if t > .9 else 0) * np.cos(np.clip(ring[:, 0] / 260, -1, 1) * np.pi / 2)
        rows.append(ring)
    body = grid(np.array(rows), wrap_u=True)
    body = body if (body.v * body.n).sum() > 0 else body.flip()
    lids = [cap(rows[0], (0, 0, -1)), cap(rows[-1], (0, 0, 1))]
    put = lambda m: m.move(c)
    car.add('Case | Body', box_uv(put(join([body, *lids])), 180), 'Leather | Main')
    zipper = np.column_stack([247 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .52, 129 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .60, np.full(96, 46.0)])
    car.add('Case | Zip', put(tube(zipper, 3.4, 8, closed=True)), 'Metal | Satin')
    car.add('Case | Piping', put(join([tube(zipper * [1, 1, 0] * [.985, .985, 0] + [0, 0, z], 3.4, 8, closed=True) for z in (92, -92)])), 'Leather | Dark')
    straps, buckles = [], []
    for x in (-132, 132):
        loop = path([(x, -133, -98), (x, -134, 60), (x, -122, 104), (x, 0, 113), (x, 122, 104), (x, 134, 60), (x, 133, -98)], n=60)
        straps.append(sweep(loop, rounded_rect(4, 32, 1.6, 2), up=(1, 0, 0), sharp=60))
        buckles.append(extrude(rounded_rect(46, 34, 7), 5, 1.6, holes=[rounded_rect(33, 20, 4)]).turn(rotation((1, 0, 0), 90)).move((x, -137, 22)))
        buckles.append(box((3.4, 5, 24), 1, 1, (x, -141, 22)))
    car.add('Case | Straps', put(join(straps)), 'Leather | Dark')
    car.add('Case | Buckles', put(join(buckles)), 'Metal | Polished')
    grips = []
    for y in (-46, 46):
        grips.append(tube(path([(-92, y, 104), (-84, y * 1.1, 140), (-40, y * .9, 164), (40, y * .9, 164), (84, y * 1.1, 140), (92, y, 104)], n=40), 7.5, 14))
    car.add('Case | Handles', put(join(grips)), 'Leather | Dark')
    car.add('Case | Cipher', put(place(emblem(34, 1.6, .3), (0, -129, 12), (0, -1, 0))), 'Metal | Polished')


def build(car, shell):
    lid(car, shell)
    bay(car, shell)
    luggage(car)
