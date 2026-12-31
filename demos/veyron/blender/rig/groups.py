"""Sorts the static parts into assemblies that can be hidden or pulled apart."""

# name: (part name prefixes, exploded offset in millimetres). A pair gets .L and .R.
ASSEMBLIES = {
    'Nose': (('Bumper', 'Splitter', 'Horseshoe', 'Badge', 'Radiator', 'Intake', 'Lamp', 'Liner | Nose'), (0, -760, 0)),
    'Wing panel': (('Fender', 'Liner | Fender'), (430, -90, 170)),
    'Sill': (('Rocker', 'Sill', 'Liner | Rocker', 'Undertray | Edge'), (470, 0, -20)),
    'Quarter': (('Quarter', 'Rear corner', 'Scoop', 'Filler', 'Liner | Quarter', 'Tail | Reflector'), (520, 150, 60)),
    'Roof': (('Roof', 'Headliner', 'Visor', 'Interior mirror', 'Window | Gutter'), (0, 40, 820)),
    'Screen': (('Windscreen', 'Cowl', 'Wiper'), (0, -330, 640)),
    'Tail': (('Tail', 'Plate', 'Exhaust |', 'Diffuser', 'Wing well', 'Wing strut | Cylinder'), (0, 860, 0)),
    'Cabin': (('Dashboard', 'Console', 'Clock', 'Radio', 'Climate', 'Shifter', 'Dial', 'Binnacle', 'Steering |', 'Column', 'Seat', 'Belt',
               'Tub', 'Tunnel', 'Rear trim', 'Bulkhead', 'Pedals', 'Vent |', 'Glovebox', 'Door jamb'), (0, 0, 330)),
    'Luggage': (('Luggage', 'Case'), (0, -200, 420)),
    'Engine': (('Charge cooler', 'Coolant', 'Hose', 'Inlet tube', 'Valley', 'Engine |', 'Turbo', 'Bay', 'Silencer', 'Exhaust | Catalyst',
                'Exhaust | Hidden'), (0, 260, 520)),
}
PAIRED = ('Wing panel', 'Sill', 'Quarter')


def sort(car):
    """Give every part that hangs straight off the body its assembly as a parent."""
    for name, (_, offset) in ASSEMBLIES.items():
        if name in PAIRED:
            car.pair(name, explode=offset)
        else:
            car.joint(name, explode=offset)
    order = sorted(((prefix, name) for name, (prefixes, _) in ASSEMBLIES.items() for prefix in prefixes), key=lambda p: -len(p[0]))
    for part in car.parts:
        if part.joint != 'Body':
            continue
        home = next((name for prefix, name in order if part.name.startswith(prefix)), None)
        if home in PAIRED:
            home += part.name[-2:] if part.name[-2:] in ('.L', '.R') else '.L'
        part.joint = home or 'Chassis'
    car.joint('Chassis', explode=(0, 0, -30))
    # Moving interior parts travel with the assembly they belong to.
    for name, joint in car.joints.items():
        if joint.parent != 'Body':
            continue
        if name.startswith(('Steering', 'Needle', 'Shifter', 'Glovebox', 'Hazard', 'Start')):
            joint.parent = 'Cabin'
        elif name.startswith('Cap'):
            joint.parent = 'Quarter' + name[-2:]
        elif name in ('WingLift', 'Spoiler'):
            joint.parent = 'Tail'
        elif name.startswith('Strut base'):
            joint.parent = 'Engine'
