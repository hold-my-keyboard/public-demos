"""Parade trousers, belt hardware, high boots and fitted flight gloves."""

from types import SimpleNamespace

from wardrobe.geometry import swatch

from . import boots, gloves, trousers


def build():
    fabrics = SimpleNamespace(
        gabardine=swatch('Cloth | Parade gabardine', '303340', .72),
        welt=swatch('Cloth | Bound seams', '1b1f26', .76),
        braid=swatch('Cloth | Service braid', '992f23', .57),
        thread=swatch('Cloth | Topstitch', '666574', .74),
        black=swatch('Leather | Charcoal hide', '23232a', .42),
        polish=swatch('Leather | Polished shell', '18191e', .27),
        rubber=swatch('Rubber | Outsole', '14151a', .73),
        steel=swatch('Armor | Brushed nickel', '7c7b78', .34, .78),
        graphite=swatch('Armor | Blackened fittings', '403e3e', .39, .6),
        inlay=swatch('Armor | Bone enamel', 'dfd3c2', .38, .12),
    )
    trousers.main(fabrics)
    trousers.belt(fabrics)
    glove = gloves.pattern()
    for side in (-1, 1):
        gloves.make(side, fabrics, glove)
        boots.make(side, fabrics)
