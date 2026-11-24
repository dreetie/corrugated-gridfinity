"""The shapes of the corrugated bin and the reinforced lid, built directly from their dimensions.

All dimensions were measured from the STEP files of the designs. The shapes are built with the
first cell centred on the origin; features.py then moves them as GenerationLocation asks.
The bottom of the bin's feet is at Z=0; the top of the lid is at Z=0.
"""
import math

import FreeCAD as App
import Part

V = App.Vector
Z = V(0, 0, 1)

# Bin
HALF = 20.75            # outer half size of one cell
CORNER = 3.75           # outer corner radius
RAMP = 0.635 / 1.1      # sideways run of a corrugation flank per mm of depth
INNER_HALF_08 = 3.047   # half width of an inner rib at depth 0.8
OUTER_HALF_0 = 2.585    # half width of an outer groove at depth 0
FOOT = ((0, 17.8, 0.8), (0.8, 18.6, 1.6), (2.6, 18.6, 1.6), (4.75, HALF, CORNER))    # z, half size, radius
HOLLOW = ((0.8, 17.469, 0.469), (1.131, 17.8, 0.8), (2.931, 17.8, 0.8), (5.55, 20.419, 3.419))

# Lid
PLATE_INSET = 3.0       # plate edge to the cell's 21 mm half pitch
LID_CORNER = 1.0
THICKNESS = 2.4
SKIN = 0.8              # plate thickness above the recess
RIM = 1.0               # width of the solid edge around the recess
RIB_WIDTH = 0.8
RIB_ROOT = -0.4         # ribs start inside the skin, so their top is not flush with the recess
RIDGE_Z = -1.2          # height of the snap ridge's peak
RIDGE_DEPTH = 0.6       # how far the snap ridge sticks out
RIDGE_INSET = 6.0       # plate corner to where the ridge starts on the plate's side
RIDGE_TAPER = 1.648 / 0.6   # how quickly the ridge's ends shorten per mm it sticks out
RIDGE_PEAK = 0.001      # half height at the peak: a loft cannot end in a true line
FLOOR_RIDGE = 5.55      # height of the bin's floor ridge, where the lid's ribs end


def rounded_rect(x0, y0, width, length, radius, z=0.0):
    """Closed wire. It always starts at the same corner, so that lofts line up."""
    x1, y1 = x0 + width, y0 + length
    r = radius
    def line(a, b):
        return Part.LineSegment(V(a[0], a[1], z), V(b[0], b[1], z)).toShape()
    def arc(cx, cy, quarter):
        circle = Part.Circle(V(cx, cy, z), Z, r)
        return Part.ArcOfCircle(circle, quarter * math.pi / 2, (quarter + 1) * math.pi / 2).toShape()
    return Part.Wire([
        line((x0 + r, y0), (x1 - r, y0)), arc(x1 - r, y0 + r, -1),
        line((x1, y0 + r), (x1, y1 - r)), arc(x1 - r, y1 - r, 0),
        line((x1 - r, y1), (x0 + r, y1)), arc(x0 + r, y1 - r, 1),
        line((x0, y1 - r), (x0, y0 + r)), arc(x0 + r, y0 + r, 2),
    ])


def polygon(points):
    return Part.makePolygon(points + points[:1])


def wall_loft(along_x, c, d0, half0, v0, top0, d1, half1, v1, top1):
    """Ruled solid through a wall, between depths d0 and d1 behind the outer face of the first wall."""
    def section(d, half, bottom, top):
        if along_x:
            at = lambda u, z: V(u, -HALF + d, z)
        else:
            at = lambda u, z: V(-HALF + d, u, z)
        return polygon([at(c - half, bottom), at(c + half, bottom), at(c + half, top), at(c - half, top)])
    return Part.makeLoft([section(d0, half0, v0, top0), section(d1, half1, v1, top1)], True, True)


def repeat(shape, step, count):
    return [shape.translated(step * i) for i in range(count)]


def both_walls(shapes, along_x, nx, ny):
    """Adds the opposite wall's copy of each shape."""
    if along_x:
        base, normal = V(0, (ny - 1) * 21, 0), V(0, 1, 0)
    else:
        base, normal = V((nx - 1) * 21, 0, 0), V(1, 0, 0)
    return shapes + [s.mirror(base, normal) for s in shapes]


def bin_rim(nx, ny, top):
    """The wall with the double lip and the rounded top, swept around the outline."""
    points = [(0, 4.75), (0.8, 4.75), (0.8, top - 4.2), (2.6, top - 2.4), (2.6, top - 1.8), (2.0, top - 1.2),
              (2.6, top - 0.6), (2.6, top), (1.9, top + 0.7), (1.9, top + 2.5), (0.7757, top + 3.6243)]
    at = lambda d, z: V(-HALF + CORNER, -HALF + d, z)
    cd, cz = 0.3514, top + 3.2
    end = (0.0, top + 3.686)
    a0 = math.atan2(points[-1][1] - cz, points[-1][0] - cd)
    a1 = math.atan2(end[1] - cz, end[0] - cd)
    mid = (a0 + a1) / 2
    middle = (cd + 0.6 * math.cos(mid), cz + 0.6 * math.sin(mid))
    edges = [Part.LineSegment(at(*a), at(*b)).toShape() for a, b in zip(points, points[1:])]
    edges.append(Part.Arc(at(*points[-1]), at(*middle), at(*end)).toShape())
    edges.append(Part.LineSegment(at(*end), at(*points[0])).toShape())
    path = rounded_rect(-HALF, -HALF, nx * 42 - 0.5, ny * 42 - 0.5, CORNER, 4.75)
    return path.makePipeShell([Part.Wire(edges)], True, False)


def make_bin(nx, ny, units):
    top = 7 * units
    outline = rounded_rect(-HALF, -HALF, nx * 42 - 0.5, ny * 42 - 0.5, CORNER, 4.75)
    floor = Part.Face(outline).extrude(V(0, 0, 0.8))

    def cell_loft(table):
        sections = [rounded_rect(-half, -half, 2 * half, 2 * half, r, z) for z, half, r in table]
        return Part.makeLoft(sections, True, True)

    def grid(shape):
        return [shape.translated(V(42 * i, 42 * j, 0)) for i in range(nx) for j in range(ny)]

    solid = floor.fuse(grid(cell_loft(FOOT))).cut(grid(cell_loft(HOLLOW)))

    inner = lambda d: INNER_HALF_08 + RAMP * (0.8 - d)
    outer = lambda d: OUTER_HALF_0 - RAMP * d
    ribs, grooves = [], []
    for along_x, n in ((True, nx), (False, ny)):
        step = V(1, 0, 0) if along_x else V(0, 1, 0)
        # Ribs inside a cell: their underside follows the hollow foot chamfer.
        rib = wall_loft(along_x, -14, 0.4, inner(0.4), 5.431, top - 4.55, 1.9, inner(1.9), 3.931, top - 3.05)
        cell = repeat(rib, step * 7, 5)
        found = [s.translated(step * 42 * i) for i in range(n) for s in cell]
        # Ribs on a cell boundary stop at the underside of the floor.
        if n > 1:
            joint = wall_loft(along_x, 21, 0.4, inner(0.4), 4.75, top - 4.55, 1.9, inner(1.9), 4.75, top - 3.05)
            found += repeat(joint, step * 42, n - 1)
        ribs += both_walls(found, along_x, nx, ny)
        # Outer grooves, in two steps because they get shallower just below the rim.
        count = 6 * n - 1
        shallow = wall_loft(along_x, -14, -0.5, outer(-0.5), 3.0, top + 3.486, 0.9, outer(0.9), 3.0, top + 2.086)
        deep = wall_loft(along_x, -14, 0.8, outer(0.8), 3.0, top + 0.386, 1.1, outer(1.1), 3.0, top + 0.086)
        grooves += both_walls(repeat(shallow.fuse(deep), step * 7, count), along_x, nx, ny)

    solid = solid.fuse([bin_rim(nx, ny, top)] + ribs).cut(grooves)
    return solid.removeSplitter()


def lid_ridges(along_x, n, nx, ny):
    corner = -21 + PLATE_INSET
    side = 42 * n - 2 * PLATE_INSET

    def section(out):
        inset = RIDGE_INSET + out * RIDGE_TAPER
        half = max(RIDGE_DEPTH - out, RIDGE_PEAK)
        u0, u1 = corner + inset, corner + side - inset
        if along_x:
            at = lambda u, z: V(u, corner - out, z)
        else:
            at = lambda u, z: V(corner - out, u, z)
        return polygon([at(u0, RIDGE_Z - half), at(u1, RIDGE_Z - half), at(u1, RIDGE_Z + half), at(u0, RIDGE_Z + half)])

    ridge = Part.makeLoft([section(-0.3), section(RIDGE_DEPTH)], True, True)
    return both_walls([ridge], along_x, nx, ny)


def lid_plate(nx, ny):
    """The lid's plate with the recess underneath, without ribs or snap ridges."""
    corner = -21 + PLATE_INSET
    width, length = 42 * nx - 2 * PLATE_INSET, 42 * ny - 2 * PLATE_INSET
    outline = rounded_rect(corner, corner, width, length, LID_CORNER, -THICKNESS)
    plate = Part.Face(outline).extrude(V(0, 0, THICKNESS))
    recess = Part.makeBox(width - 2 * RIM, length - 2 * RIM, THICKNESS - SKIN + 1,
                          V(corner + RIM, corner + RIM, -THICKNESS - 1))
    return plate.cut(recess)


def make_lid(nx, ny, units, ribs=True, rib_width=RIB_WIDTH):
    corner = -21 + PLATE_INSET
    width, length = 42 * nx - 2 * PLATE_INSET, 42 * ny - 2 * PLATE_INSET
    solid = lid_plate(nx, ny)

    depth = 7 * units - FLOOR_RIDGE + RIB_ROOT
    tools = []
    for i in range(nx - 1 if ribs else 0):
        tools.append(Part.makeBox(rib_width, length, depth, V(21 + 42 * i - rib_width / 2, corner, RIB_ROOT - depth)))
    for j in range(ny - 1 if ribs else 0):
        tools.append(Part.makeBox(width, rib_width, depth, V(corner, 21 + 42 * j - rib_width / 2, RIB_ROOT - depth)))
    tools += lid_ridges(True, nx, nx, ny) + lid_ridges(False, ny, nx, ny)
    return solid.fuse(tools).removeSplitter()

