"""Recessed upper teeth and oral cavity for parted-lip expressions."""
from math import sin, pi
import numpy as np
from .registration import register
from .eyes import material, surface


def build():
    enamel = material('Teeth | ivory', (.54,.46,.37), .34, True)
    vertices, faces, colors = [], [], []
    for sign in (-1, 1):
        start = 0
        for tooth, width in enumerate((.83, .65, .61, .55)):
            base = len(vertices)
            for i in range(9):
                t = i/8
                for k in range(9):
                    u = k/4-1
                    x = start + width*(.5 + .501*u*(1-.075*(1-t)**9))
                    z = 4.448 + .055*(tooth==1) + .049*u**4 + t*.9
                    y = -9.035 + .202*x*x + .062*u**4 - .047*sin(pi*t)
                    tone = (.59 - .27*t - .14*u**6) * (1 - .17*tooth)
                    vertices.append((sign*x,y,z))
                    colors.append((tone, tone*.86, tone*.71, 1))
                    j = base + 9*i+k
                    if k and i:
                        quad = (j-10, j-9, j, j-1)
                        faces.append(quad if sign==1 else quad[::-1])
            start += width
    surface('Upper dental arch', register(np.array(vertices)).tolist(), faces, enamel, colors)
    shade = material('Mouth | inner lip', (.023,.0035,.004), .8)
    vertices, faces = [], []
    for i in range(37):
        x = (i-18)/7.8
        for z in (2.97,5.48):
            vertices.append((x, -8.84 + .218*x*x, z))
        if i:
            j = i*2
            faces.append((j-2,j,j+1,j-1))
    surface('Oral cavity', register(np.array(vertices)).tolist(), faces, shade)
