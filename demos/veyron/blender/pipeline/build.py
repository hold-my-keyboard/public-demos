"""Builds the Veyron from nothing: geometry, rig, shading, scene file, GLB and stills.

    blender --background --factory-startup --python-exit-code 1 \
        --python demos/veyron/blender/pipeline/build.py -- --all

Pick single outputs with --glb, --blend, --shadow, --airflow, --poster and --cover. --views renders the
fixed review cameras, closed and open, into a folder.
"""
import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402

from kernel import blend  # noqa: E402
from look import materials, occlusion, studio, textures  # noqa: E402
from parts import bodywork, cabin, chassis, doors, engine, front, glazing, tail, trunk, wheels  # noqa: E402
from parts.kit import Car  # noqa: E402
from pipeline import airflow, export, optimise  # noqa: E402
from rig import assembly, groups, showreel  # noqa: E402
from shape import blueprint  # noqa: E402
from shape.panels import Shell  # noqa: E402

DEMO = HERE.parent
MODULES = (doors, trunk, engine, bodywork, front, tail, wheels, glazing, cabin, chassis)
OPEN_VIEWS = {'door': ('Door',), 'luggage': ('Bonnet',), 'engine open': ('Deck',), 'engine bay': ('Deck',), 'bay left': ('Deck',)}


def arguments():
    p = argparse.ArgumentParser(prog='build.py')
    p.add_argument('--all', action='store_true', help='write every published file')
    for name in ('glb', 'blend', 'shadow', 'poster', 'cover', 'airflow'):
        p.add_argument('--' + name, type=Path)
    p.add_argument('--views', type=Path, help='folder for review renders')
    p.add_argument('--only', nargs='*', help='limit --views to these names')
    p.add_argument('--samples', type=int, default=96)
    p.add_argument('--card', type=int, help='use a single graphics card by index')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if a.all:
        a.glb = a.glb or DEMO / 'assets/veyron.glb'
        a.blend = a.blend or HERE / 'scenes/veyron.blend'
        a.shadow = a.shadow or DEMO / 'assets/shadow.png'
        a.poster = a.poster or DEMO / 'assets/poster.webp'
        a.cover = a.cover or DEMO / 'assets/cover.webp'
        a.airflow = a.airflow or DEMO / 'assets/airflow.json'
    return a


class Clock:
    def __init__(self):
        self.start = self.last = time.time()

    def __call__(self, label):
        now = time.time()
        print(f'{now - self.start:7.1f}s  {label}  (+{now - self.last:.1f}s)', flush=True)
        self.last = now


def model(tick):
    shell = Shell()
    tick('envelope faired')
    car = Car()
    for module in MODULES:
        module.build(car, shell)
    car.settle(blueprint.LENGTH, blueprint.WIDTH, blueprint.HEIGHT)
    groups.sort(car)
    tick(f'{len(car.parts)} parts drawn')
    pieces, before, after = optimise.optimise(car)
    tick(f'{before:,} triangles thinned to {after:,} in {len(pieces)} meshes')
    occlusion.occlude(pieces, lambda joint, local: assembly.pose(car, joint, lambda j: 0, local),
                      lambda joint, local: assembly.pose(car, joint, assembly.opened, local),
                      apart=lambda joint, local: assembly.pose(car, joint, lambda j: 0, local, apart=1),
                      share=lambda joint: groups.light_from_apart(car, joint))
    tick('occlusion traced')
    return car, pieces


def review(args, car, nodes, scene, tick):
    args.views.mkdir(parents=True, exist_ok=True)
    for name in args.only or [v for v in studio.VIEWS if v not in ('poster', 'cover')]:
        moved = [n for n in car.joints if n.split('.')[0] in OPEN_VIEWS.get(name, ())]
        for n in moved:
            assembly.set_joint(nodes[n], car.joints[n], car.joints[n].travel[1])
        assembly.follow(car, nodes, lambda j: j.travel[1] if j.name in moved else 0)
        studio.still(scene, name, str(args.views / (name.replace(' ', '_') + '.png')), 1500, 940, args.samples)
        for n in moved:
            assembly.set_joint(nodes[n], car.joints[n], 0)
        assembly.follow(car, nodes, lambda j: 0)
        tick('rendered ' + name)


def pick_card(index):
    if index is None:
        return
    cards = [d for d in bpy.context.preferences.addons['cycles'].preferences.devices if d.use]
    for k, d in enumerate(cards):
        d.use = k == index % len(cards)


def main():
    args, tick = arguments(), Clock()
    blend.clear()
    materials.reset()
    scene = bpy.context.scene
    car, pieces = model(tick)
    nodes = assembly.assemble(car, pieces, textures.library())
    objects = list(scene.objects)
    tick('assembled')
    if args.views:
        studio.light(scene)
        blend.use_gpu(scene)
        pick_card(args.card)
        review(args, car, nodes, scene, tick)
        if not any((args.glb, args.blend, args.shadow, args.poster, args.cover, args.airflow)):
            return
    showreel.animate(car, nodes)
    if args.glb:
        args.glb.parent.mkdir(parents=True, exist_ok=True)
        export.write(args.glb, objects)
        tick(f'{args.glb.name} {args.glb.stat().st_size / 1e6:.1f} MB')
    if args.airflow:
        airflow.trace(pieces, lambda joint, local: assembly.pose(car, joint, lambda j: 0, local), args.airflow)
        tick(args.airflow.name)
    if args.shadow:
        studio.ground_shadow(scene, str(args.shadow))
        tick(args.shadow.name)
    if not args.views:
        studio.light(scene)
    # The gallery card is squarer than the viewer, so it gets a picture of its own.
    for name, path, size in (('cover', args.cover, (1400, 1100)), ('poster', args.poster, (1920, 1200))):
        if path:
            studio.still(scene, name, str(path), *size, max(args.samples, 384))
            tick(path.name)
    studio.camera(scene, 'poster')
    if args.blend:
        args.blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend), compress=True)
        tick(f'{args.blend.name} {args.blend.stat().st_size / 1e6:.1f} MB')


main()
