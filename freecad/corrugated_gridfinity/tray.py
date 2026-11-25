"""Tool trays: a pocket for tools that hangs under a lid, made from one sketch or SubShapeBinder.

A tray is a feature in a PartDesign Body that starts from a lid (the lid is the Body's base
feature), so it follows the lid, and the user can add their own PartDesign features around it.
It adds the tray's walls and floor and then cuts its hole, which also cuts away the lid's ribs
inside the hole. It cuts the holes of the trays before it again, so trays may touch or overlap.
A print-friendly floor narrows like a roof below the hole, so the lid prints upside down
without bridging over the hole.
"""
import math
import os
import shutil
import subprocess
import sys
import tempfile

import FreeCAD as App
import Part

from . import features, geometry

V = App.Vector
GROUP = "Tool tray"
RESULT = "Result (calculated)"
SHAPES = ["Outside of the tray", "Hole"]


def body_of(obj):
    for parent in obj.InList:
        if parent.TypeId == "PartDesign::Body" and obj in parent.Group:
            return parent
    return None


def lid_of_body(body):
    base = getattr(body, "BaseFeature", None) if body else None
    return base if features.is_lid(base) else None


def lid_frame(body, lid):
    """Placement from the lid's own drawing coordinates (top at Z=0, first cell centred) to the Body's.

    It goes by the Body's copy of the lid, so the tray always matches the lid shape it builds on.
    """
    copies = [o for o in body.Group if o.TypeId == "PartDesign::FeatureBase"]
    where = copies[0].Placement if copies else body.Placement.inverse().multiply(lid.Placement)
    move = features.offset(lid.xGridUnits, lid.yGridUnits, lid.GenerationLocation)
    return where.multiply(App.Placement(move, App.Rotation()))


def max_hang(lid):
    """How far below the top of the lid the tray may reach: down to the bin's floor ridge."""
    return 7 * lid.HeightUnits - geometry.FLOOR_RIDGE


def flat_profile(source, to_lid):
    """The source's shape seen from above, as faces at Z=0 in the lid's coordinates."""
    shape = Part.getShape(source).copy()
    shape.Placement = to_lid.multiply(shape.Placement)
    if shape.Solids:
        import TechDraw
        faces = [Part.Face(TechDraw.findShapeOutline(shape, 1.0, V(0, 0, 1)))]
    elif shape.Faces:
        faces = shape.Faces
    else:
        wires = [w for w in shape.Wires if w.isClosed()]
        if not wires:
            raise ValueError(f"{source.Label} has no closed outline. Close the shape in the sketch.")
        faces = Part.makeFace(wires, "Part::FaceMakerBullseye").Faces
    flat = []
    for face in faces:
        normal = face.normalAt(*face.ParameterRange[::2])
        if abs(abs(normal.z) - 1) > 1e-6:
            raise ValueError(f"{source.Label} is not lying flat. Draw it parallel to the top of the lid.")
        flat.append(face.translated(V(0, 0, -face.BoundBox.ZMin)))
    profile = flat[0].fuse(flat[1:]) if len(flat) > 1 else flat[0]
    return profile.removeSplitter()


ROOF_STEP = 0.5     # height of one step of a stepped roof, the fallback when a smooth one fails


def sloped_profile(run, down):
    """The roof's profile for evolved_under: a straight line, `run` mm inward per mm down."""
    return Part.makePolygon([V(0, 0, 0), V(0, down * run, -down)])


def freecad_cmd():
    """FreeCAD's command-line program (no window), or None if it can't be found."""
    folders = [os.path.join(App.getHomePath(), "bin"), os.path.dirname(sys.executable)]
    for folder in folders:
        for name in ("FreeCADCmd", "freecadcmd", "FreeCADCmd.exe", "freecadcmd.exe"):
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                return path
    return None


def evolve_elsewhere(face, profile):
    """OCC's sweep of `profile` around `face`, run in a separate FreeCADCmd.

    makeEvolved can crash FreeCAD outright on some shapes; there it only ends the helper
    process. Returns None if it crashed, failed or took too long.
    """
    program = freecad_cmd()
    if program is None:
        return None
    folder = tempfile.mkdtemp(prefix="corrugated_gridfinity_")
    try:
        paths = [os.path.join(folder, name) for name in ("face.brep", "profile.brep", "result.brep")]
        face.exportBrep(paths[0])
        profile.exportBrep(paths[1])
        env = dict(os.environ, CORRUGATED_GRIDFINITY_EVOLVE="|".join(paths))
        worker = os.path.join(os.path.dirname(os.path.abspath(__file__)), "evolve_worker.py")
        try:
            subprocess.run([program, worker], env=env, capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            return None
        if not os.path.isfile(paths[2]):
            return None
        return Part.read(paths[2])
    except Exception:
        return None
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def repaired(solid):
    """makeEvolved's result is often slightly faulty. These repairs, in this order, fixed every
    case seen so far (all safe: only the sweep itself ever crashed)."""
    if not solid.isValid():
        solid.fix(1e-7, 1e-7, 1e-7)
    if not solid.isValid():
        refined = solid.removeSplitter()
        refined.fix(1e-7, 1e-7, 1e-7)
        if refined.isValid():
            return refined
    if not solid.isValid():
        solid.fix(1e-4, 1e-4, 1e-4)
    return solid


def evolved_under(face, profile):
    """A solid hanging under a flat face at Z=0, made by sweeping `profile` around its outline.

    The profile lies in the plane X=0: Y is how far inside the outline, -Z how far down. OCC's
    sweep also handles islands and inside corners. It returns None when OCC fails or crashes,
    which happens with some curves.
    """
    down = profile.BoundBox.ZLength + 1
    solid = evolve_elsewhere(face, profile)
    if solid is None or solid.isNull():
        return None
    solid = repaired(solid)
    if solid.BoundBox.ZMax > -solid.BoundBox.ZMin:      # the outline ran the other way round
        solid = solid.mirror(V(0, 0, 0), V(0, 0, 1))
    box, grown = solid.BoundBox, face.BoundBox
    grown.enlarge(0.01)
    if not solid.isValid() or not solid.Solids or not 0 < solid.Volume < face.Area * down \
            or not grown.isInside(V(box.XMin, box.YMin, 0)) or not grown.isInside(V(box.XMax, box.YMax, 0)):
        return None
    return solid


def as_polygons(face, shortest=0.0):
    """The face with its curves replaced by many short straight lines (at most 0.02 mm off).

    With `shortest`, points closer together than that are dropped, so tiny edges (like the small
    rounded corner an inward offset leaves at an inside corner) disappear: OCC's sweep often
    fails on those.
    """
    wires = []
    for wire in face.Wires:
        points = [V(p.x, p.y, 0) for p in wire.discretize(Deflection=0.02)]    # exactly flat, too
        if points[0].isEqual(points[-1], 1e-9):
            points.pop()
        kept = [points[0]]
        for p in points[1:]:
            if (p - kept[-1]).Length >= max(shortest, 1e-6):
                kept.append(p)
        if len(kept) > 3 and (kept[0] - kept[-1]).Length < shortest:
            kept.pop()
        wires.append(Part.makePolygon(kept + [kept[0]]))
    return Part.Face(wires, "Part::FaceMakerBullseye")


def stepped_roof(face, height, inset):
    """Thin flat steps under a face at Z=0; `inset(u)` is how far in the sides are at u mm down."""
    steps = []
    count = int(math.ceil(height / ROOF_STEP - 1e-6))
    for k in range(count):
        z0, z1 = -k * ROOF_STEP, max(-(k + 1) * ROOF_STEP, -height)
        try:
            layer = face.makeOffset2D(-inset(-z1)) if inset(-z1) > 1e-6 else face
        except Exception:      # OCC reports failed offsets with several error types
            break
        if layer.isNull() or not layer.Faces or layer.Area < 1e-3:
            break
        steps.append(layer.translated(V(0, 0, z0 - layer.BoundBox.ZMin)).extrude(V(0, 0, z1 - z0)))
    return steps


def sweep_under(shape, top, height, profiles, inset):
    """Solids that hang down from the flat `shape` at Z=`top`, narrowing as the profile says.

    `profiles` are tried in turn (for each outline: as drawn, then as straight lines) until
    one sweeps without failing.
    `inset(u)` gives the same profile as a function (how far in at u mm down), for the stepped
    fallback. The result is cut off flat `height` mm down. Also returns the outline it was made
    for: curves OCC can't sweep are replaced by short straight lines, and the hole above must use
    those too, or the two outlines nearly touch and the shape breaks.
    """
    used, found = [], []
    for face in shape.Faces:
        z = face.BoundBox.ZMin
        face = face.translated(V(0, 0, -z))
        # Offset curves are often not quite flat; those go straight to the straight-line version.
        solid = None
        for profile in profiles:
            if isinstance(face.Surface, Part.Plane):
                solid = evolved_under(face, profile)
            for shortest in (0.0, 0.5, 1.5):
                if solid is not None:
                    break
                try:
                    simple = as_polygons(face, shortest)
                except Exception:
                    continue
                solid = evolved_under(simple, profile)
                if solid is not None:
                    face = simple
            if solid is not None:
                break
        used.append(face.translated(V(0, 0, z)))
        if solid is None:
            found += [s.translated(V(0, 0, top)) for s in stepped_roof(face, height, inset)]
            continue
        box = face.BoundBox
        slab = Part.makeBox(box.XLength + 2, box.YLength + 2, height, V(box.XMin - 1, box.YMin - 1, -height))
        found += [s.translated(V(0, 0, top)) for s in solid.common(slab).Solids]
    outline = used[0].fuse(used[1:]).removeSplitter() if len(used) > 1 else used[0]
    return outline, found


def roof(shape, top, height, run):
    """A roof under `shape`: each side slopes inward `run` mm per mm down, cut off flat at `height`."""
    down = shape.BoundBox.DiagonalLength / run + height + 1     # far enough to close the roof
    return sweep_under(shape, top, height, [sloped_profile(run, down)], lambda u: u * run)


def bowl_points(radius, angle, count=40):
    """Points on a finger scoop's curve, as (how far in, how far down), and the angle it ends at."""
    end = math.radians(angle if angle else 90)
    return [(radius * (1 - math.cos(end * i / count)), radius * math.sin(end * i / count))
            for i in range(count + 1)], end


def bowl_profile(radius, angle, down, smooth=True):
    """A finger scoop's profile: a quarter circle from straight down at the rim, or, with `angle`,
    only until it slopes `angle` degrees from vertical, then straight on at that slope.

    Smooth: the circle is a B-spline through 40 points on it. Otherwise 40 straight pieces, which
    show faint rings but sweep where the B-spline fails. (A true arc crashed OCC's sweep.)
    """
    pairs, end = bowl_points(radius, angle)
    points = [V(0, inward, -drop) for inward, drop in pairs]
    step = V(0, math.sin(end), -math.cos(end)) if angle else V(0, 1, 0)
    last = points[-1]
    tail = Part.LineSegment(last, last + step * down).toShape()
    if not smooth:
        return Part.Wire(Part.makePolygon(points).Edges + [tail])
    curve = Part.BSplineCurve()
    curve.interpolate(points)
    return Part.Wire([curve.toShape(), tail])


def round_hole(face):
    """The centre and radius if the face is a plain disc, else None."""
    if len(face.Wires) != 1 or len(face.Edges) != 1:
        return None
    curve = face.Edges[0].Curve
    if not isinstance(curve, Part.Circle):
        return None
    return curve.Center, curve.Radius


def revolved_bowl(center, size, height, radius, angle):
    """A finger scoop's bowl under a disc of radius `size`, made by spinning its profile around
    the middle: smooth, exact, and without the sweep that can crash."""
    pairs, end = bowl_points(radius, angle)
    points = [V(size - inward, 0, -drop) for inward, drop in pairs]
    far = size + height + radius + 10
    last = points[-1]
    step = V(-math.sin(end), 0, -math.cos(end)) if angle else V(-1, 0, 0)
    curve = Part.BSplineCurve()
    curve.interpolate(points)
    tip = last + step * far
    edges = [curve.toShape(), Part.LineSegment(last, tip).toShape()]
    left = min(tip.x, -far) - 1
    corners = [tip, V(left, 0, tip.z), V(left, 0, 1), V(size, 0, 1), points[0]]
    edges += [Part.LineSegment(p, q).toShape() for p, q in zip(corners, corners[1:])]
    region = Part.Face(Part.Wire(edges))
    region = region.common(Part.Face(Part.makePolygon([V(0, 0, 0), V(size + 1, 0, 0), V(size + 1, 0, -height),
                                                       V(0, 0, -height), V(0, 0, 0)])))
    bowl = region.Faces[0].revolve(V(0, 0, 0), V(0, 0, 1), 360)
    return Part.Solid(Part.Shell(bowl.Faces)) if bowl.ShapeType != "Solid" else bowl


def bowl_inset(radius, angle):
    end = math.radians(angle if angle else 90)
    u_end = radius * math.sin(end)

    def inset(u):
        if u <= u_end:
            return radius - math.sqrt(max(radius * radius - u * u, 0))
        if not angle:
            return 1e9
        return radius * (1 - math.cos(end)) + (u - u_end) * math.tan(end)
    return inset


def fuse_all(solids):
    return solids[0].fuse(solids[1:]) if len(solids) > 1 else solids[0]


def earlier_trays(obj):
    """The tool trays before this one in its Body, nearest first."""
    found, feature = [], getattr(obj, "BaseFeature", None)
    while feature is not None:
        if isinstance(getattr(feature, "Proxy", None), ToolTray):
            found.append(feature)
        feature = getattr(feature, "BaseFeature", None)
    return found


class ToolTray:
    def __init__(self, obj):
        obj.Proxy = self
        obj.addProperty("App::PropertyLinkGlobal", "Profile", GROUP,
                        "Sketch or SubShapeBinder with the tray's shape, seen from above")
        obj.addProperty("App::PropertyEnumeration", "ProfileIs", GROUP,
                        "Is the shape the outside of the tray's walls, or the hole for the tool?")
        obj.ProfileIs = SHAPES
        obj.ProfileIs = "Hole"
        obj.addProperty("App::PropertyLength", "Depth", GROUP, "Depth of the hole, from the top of the lid")
        obj.addProperty("App::PropertyLength", "WallThickness", GROUP, "Thickness of the tray's walls")
        obj.addProperty("App::PropertyLength", "FloorThickness", GROUP, "Thickness of the tray's floor")
        obj.addProperty("App::PropertyLength", "MaxDepth", RESULT,
                        "The deepest the hole can be with this floor, so the tray stays above the bin's floor")
        obj.setPropertyStatus("MaxDepth", "ReadOnly")
        obj.Depth, obj.WallThickness, obj.FloorThickness = 10, 1.2, 1.0
        self.add_newer_properties(obj, new=True)

    def add_newer_properties(self, obj, new=False):
        """Also runs on opening a file. Trays from older versions keep their old shape."""
        if not hasattr(obj, "RemoveRibsUnderTray"):
            obj.addProperty("App::PropertyBool", "RemoveRibsUnderTray", GROUP,
                            "Lets the lid's ribs stop at the tray's walls, instead of carrying on under its floor")
            obj.RemoveRibsUnderTray = new
        if not hasattr(obj, "PrintFriendlyFloor"):
            obj.addProperty("App::PropertyBool", "PrintFriendlyFloor", GROUP,
                            "Gives the hole a roof-shaped bottom below the tool, so the lid prints upside down "
                            "with little or no support. The tool still rests at Depth.")
            obj.PrintFriendlyFloor = False
        if not hasattr(obj, "LedgeWidth"):
            obj.addProperty("App::PropertyLength", "LedgeWidth", GROUP,
                            "With a print-friendly floor: width of the flat edge the tool rests on at Depth, "
                            "before the floor slopes down. Up to about 1 mm prints without support.")
            obj.LedgeWidth = 1.0
        if not hasattr(obj, "OverhangAngle"):
            obj.addProperty("App::PropertyAngle", "OverhangAngle", GROUP,
                            "The steepest overhang your printer handles well, measured from straight up. "
                            "Larger makes a flatter, shallower roof.")
            obj.OverhangAngle = 45

    def onDocumentRestored(self, obj):
        self.add_newer_properties(obj)

    noun = "tray"

    @staticmethod
    def hole_of(obj, profile):
        """The hole's outline, from the profile and what ProfileIs says it is."""
        if obj.ProfileIs == "Hole":
            return profile
        try:
            hole = profile.makeOffset2D(-obj.WallThickness.Value)
        except Exception:      # OCC reports failed offsets with several error types
            hole = None
        if hole is None or hole.isNull() or hole.Area < 1e-6:
            raise ValueError("The shape is too small for walls this thick.")
        return hole

    def below(self, obj, hole, depth, floor, limit):
        """What hangs under the lid: (hole outline, cutters, extra wall solids, bottom of the walls).

        The walls are a prism of the outline down to `bottom`, plus the extra solids. A tray has a
        flat floor, or a roof under a ledge when its floor is print-friendly.
        """
        angle = obj.OverhangAngle.Value
        if obj.PrintFriendlyFloor and not 0 < angle < 90:
            raise ValueError("OverhangAngle must be between 0 and 90 degrees. 45 suits most printers.")
        # Below a sloped floor, the walls are the roof shifted down far enough that the floor is
        # FloorThickness thick at right angles to the slope.
        sloped = obj.PrintFriendlyFloor
        drop = floor / math.sin(math.radians(angle)) if sloped else floor
        spare = limit - depth - drop       # room below the hole for a roof
        sloped = sloped and spare > 1e-3
        under, ledge = [], obj.LedgeWidth.Value
        if sloped:
            inner = hole
            if ledge > 1e-6:
                try:
                    inner = hole.makeOffset2D(-ledge)
                except Exception:      # OCC reports failed offsets with several error types
                    inner = None
            if inner is not None and not inner.isNull() and inner.Faces:
                used, under = roof(inner, -depth, spare, math.tan(math.radians(angle)))
                if ledge <= 1e-6:
                    hole = used     # the hole's edge is the roof's edge: they must be the very same curve
            # Where the hole is too narrow for a ledge, it keeps a flat floor.
        cutter = [hole.translated(V(0, 0, 1)).extrude(V(0, 0, -(depth + 1)))] + under
        extra = [s.translated(V(0, 0, -drop)) for s in under] if sloped else []
        return hole, cutter, extra, -(depth + (drop if sloped else floor))

    def report(self, obj):
        """Lets a subclass fill in its calculated values after building."""

    def trim_walls(self, walls):
        """Lets a subclass shape the walls (in the lid's coordinates) after they are made."""
        return walls

    def extra_key(self, obj):
        """Settings of a subclass that change its shape, for the cache."""
        return ()

    def parts(self, obj, body, lid):
        """Like build, but remembers the result, because every later tray asks for it again."""
        source = obj.Profile
        shape = getattr(source, "Shape", None)
        key = (obj.ProfileIs, obj.Depth.Value, obj.WallThickness.Value, obj.FloorThickness.Value,
               obj.RemoveRibsUnderTray, obj.PrintFriendlyFloor, obj.OverhangAngle.Value, obj.LedgeWidth.Value,
               lid.xGridUnits, lid.yGridUnits, lid.HeightUnits, lid.GenerationLocation,
               source.Name if source else None, shape.hashCode() if shape else None,
               str(shape.Placement.Matrix) if shape else None, str(source.getGlobalPlacement()) if source else None,
               str(lid_frame(body, lid).Matrix), str(body.Placement.Matrix), type(self).__name__,
               self.extra_key(obj))
        cached = getattr(self, "cache", None)
        if cached and cached[0] == key:
            return [s.copy() if s is not None else None for s in cached[1]]
        result = self.build(obj, body, lid)
        self.cache = (key, result)
        return [s.copy() if s is not None else None for s in result]

    def build(self, obj, body, lid):
        """The tray's walls (solid), its hole (cutter) and what to clear under it, in the Body's coordinates.

        It changes nothing on `obj`, because later trays also call it to see where this tray is.
        """
        if obj.Profile is None:
            raise ValueError("Choose a sketch or SubShapeBinder in Profile.")
        depth, wall, floor = obj.Depth.Value, obj.WallThickness.Value, obj.FloorThickness.Value
        limit = max_hang(lid)
        if wall <= 0 or floor <= 0 or depth <= 0:
            raise ValueError("Depth, wall thickness and floor thickness must be more than 0.")
        if depth + floor > limit + 1e-6:
            raise ValueError(f"The {self.noun} is too deep: depth + floor is {depth + floor:.2f} mm, but only "
                             f"{limit:.2f} mm fits above the bin's floor. Make Depth at most {limit - floor:.2f} mm.")

        frame = lid_frame(body, lid)
        profile = flat_profile(obj.Profile, frame.inverse().multiply(body.Placement.inverse()))
        hole = self.hole_of(obj, profile)
        self.where = (body, lid)
        hole, cutter, extra_walls, bottom = self.below(obj, hole, depth, floor, limit)
        outer = hole.makeOffset2D(wall) if obj.ProfileIs == "Hole" else profile

        corner = -21 + geometry.PLATE_INSET
        plate = Part.Face(geometry.rounded_rect(corner, corner, 42 * lid.xGridUnits - 2 * geometry.PLATE_INSET,
                                                42 * lid.yGridUnits - 2 * geometry.PLATE_INSET, geometry.LID_CORNER))
        if outer.cut(plate).Area > 0.01:
            raise ValueError(f"The {self.noun} sticks out past the edge of the lid. Make the shape smaller or move it.")

        # The walls start inside the lid's plate, not at its top: walls that reach the top would
        # split the lid's top face along their outline. (removeSplitter can't merge it again: on
        # sloped floors it leaves shapes that later booleans fail on.)
        start = -geometry.SKIN / 2
        walls = fuse_all([outer.translated(V(0, 0, start)).extrude(V(0, 0, bottom - start))] + extra_walls)
        walls = self.trim_walls(walls)
        cutter = fuse_all(cutter)

        footprint = None
        if obj.RemoveRibsUnderTray:
            # Everything under the outline below the plate's skin, except the plate's own rim.
            top = -geometry.SKIN
            footprint = outer.translated(V(0, 0, top)).extrude(V(0, 0, -(limit + 1) - top))
            footprint = footprint.cut(geometry.lid_plate(lid.xGridUnits, lid.yGridUnits))
        for shape in (walls, cutter, footprint):
            if shape is not None:
                shape.Placement = frame.multiply(shape.Placement)
        return walls, cutter, footprint

    def execute(self, obj):
        self.add_newer_properties(obj)
        body = body_of(obj)
        lid = lid_of_body(body)
        if lid is None:
            raise ValueError(f"A {self.noun} must be in a Body that starts from a reinforced lid.")
        base = obj.BaseFeature.Shape if obj.BaseFeature else None
        if base is None or base.isNull():
            raise ValueError(f"The {self.noun} has nothing to build on.")
        most = max(max_hang(lid) - obj.FloorThickness.Value, 0)
        if abs(obj.MaxDepth.Value - most) > 1e-9:
            obj.MaxDepth = most
        walls, cutter, footprint = self.parts(obj, body, lid)
        self.report(obj)

        # Earlier trays on this lid: this tray must not fill their holes or remove their walls.
        others = []
        for other in earlier_trays(obj):
            try:
                others.append(other.Proxy.parts(other, body, lid))
            except Exception:
                pass        # that tray shows its own error
        shape = base
        if footprint is not None:
            keep = [w for w, _, _ in others]
            shape = shape.cut(footprint.cut(keep) if keep else footprint)
        # No removeSplitter: on sloped floors it can leave a shape that later booleans can't use.
        # The walls are built so that the lid's top stays one face without it.
        obj.Shape = shape.fuse(walls).cut([cutter] + [c for _, c, _ in others])

    def dumps(self):
        return None

    def loads(self, state):
        return None

    __getstate__ = dumps
    __setstate__ = loads


class FingerScoop(ToolTray):
    """A rounded hollow, drawn overlapping a tool's hole, to get a finger under the tool."""

    noun = "finger scoop"

    def __init__(self, obj):
        super().__init__(obj)
        obj.Depth = 8

    def add_newer_properties(self, obj, new=False):
        super().add_newer_properties(obj, new)
        obj.setEditorMode("LedgeWidth", 2)
        for prop, tip in (("Depth", "Depth of the scoop's lowest point, from the top of the lid"),
                          ("PrintFriendlyFloor", "Round sides, but the bottom comes to a point at OverhangAngle, "
                                                 "so the lid prints upside down without support. Off: a round bowl.")):
            try:
                obj.setDocumentation(prop, tip)
            except Exception:
                pass        # older FreeCAD without setDocumentation keeps the tray's tooltip

    def below(self, obj, hole, depth, floor, limit):
        angle = obj.OverhangAngle.Value if obj.PrintFriendlyFloor else 0
        if obj.PrintFriendlyFloor and not 0 < angle < 90:
            raise ValueError("OverhangAngle must be between 0 and 90 degrees. 45 suits most printers.")
        # A bowl from the top of the lid: its sides start straight down and curve inward,
        # with the curve's radius equal to the depth.
        # Round scoops are spun around their middle: smooth and reliable. Other shapes are swept.
        bowl, used, rest = [], [], []
        for face in hole.Faces:
            disc = round_hole(face)
            solid = None
            if disc is not None:
                center, radius = disc
                try:
                    solid = revolved_bowl(center, radius, depth, depth, angle).translated(center)
                    if not solid.isValid() or solid.Volume <= 0:
                        solid = None
                except Exception:
                    solid = None
            if solid is None:
                rest.append(face)
            else:
                bowl.append(solid)
                used.append(face)
        if rest:
            shape = rest[0] if len(rest) == 1 else Part.Compound(rest)
            size = shape.BoundBox.DiagonalLength
            profiles = [bowl_profile(depth, angle, size + depth + 1, smooth) for smooth in (True, False)]
            outline, swept = sweep_under(shape, 0, depth, profiles, bowl_inset(depth, angle))
            bowl += swept
            used += outline.Faces
        hole = used[0].fuse(used[1:]).removeSplitter() if len(used) > 1 else used[0]
        cutter = [hole.translated(V(0, 0, 1)).extrude(V(0, 0, -1))] + bowl
        return hole, cutter, [], -(depth + floor)


class Ramp(ToolTray):
    """A hollow whose bottom slopes up from a tool's hole to the top of the lid, to slide a tool out."""

    noun = "ramp"

    def add_newer_properties(self, obj, new=False):
        super().add_newer_properties(obj, new)
        if not hasattr(obj, "RampDirection"):
            obj.addProperty("App::PropertyAngle", "RampDirection", GROUP,
                            "Which way the ramp goes down, seen from above: 0 = towards +X (right), "
                            "90 = towards +Y (back), 180 = left, 270 = front. Set to point at the tool.")
        if not hasattr(obj, "RampSlope"):
            obj.addProperty("App::PropertyAngle", "RampSlope", RESULT,
                            "How steep the ramp is, from flat. Upside down, below about 45 it needs support.")
            obj.setPropertyStatus("RampSlope", "ReadOnly")
        for prop in ("LedgeWidth", "OverhangAngle", "PrintFriendlyFloor"):
            obj.setEditorMode(prop, 2)
        try:
            obj.setDocumentation("Depth", "Depth of the ramp's deep end, from the top of the lid")
        except Exception:
            pass

    def tool_holes(self, obj):
        """The holes of the other tool trays in the Body, in the lid's coordinates."""
        body, lid = self.where
        holes = []
        for other in body.Group:
            if type(getattr(other, "Proxy", None)) is ToolTray and other.Profile is not None:
                try:
                    holes.append(hole_outline(other, body, lid))
                except Exception:
                    pass        # that tray shows its own error
        return holes

    def extra_key(self, obj):
        body = body_of(obj)
        others = []
        for other in body.Group if body else []:
            if type(getattr(other, "Proxy", None)) is ToolTray and other.Profile is not None:
                shape = getattr(other.Profile, "Shape", None)
                others.append((other.Name, other.ProfileIs, other.WallThickness.Value,
                               shape.hashCode() if shape else None, str(other.Profile.getGlobalPlacement())))
        return (obj.RampDirection.Value, tuple(others))

    def below(self, obj, hole, depth, floor, limit):
        a = math.radians(obj.RampDirection.Value)
        d = V(math.cos(a), math.sin(a), 0)
        along = lambda shape: [p.dot(d) for edge in shape.Edges for p in edge.discretize(24)]
        s0 = min(along(hole))
        # The ramp reaches its full depth where it meets a tool's hole, so a sliding tool
        # doesn't catch on a step there.
        free = hole
        for other in self.tool_holes(obj):
            free = free.cut(other)
        if free.isNull() or free.Area < 0.01:
            raise ValueError("The ramp lies completely inside a tool's hole. Let it stick out of the hole.")
        s1 = max(along(free))
        length = s1 - s0
        if length < 0.5:
            raise ValueError("The ramp is too short in its direction. Check RampDirection.")
        self.slope = math.degrees(math.atan2(depth, length))
        self.plane = (s0, length, depth)
        self.obj, self.floor = obj, floor
        cutter = [hole.translated(V(0, 0, 2)).extrude(V(0, 0, -(depth + 2))).common(self.above_ramp(obj, hole, 0))]
        return hole, cutter, [], -(depth + floor)

    def above_ramp(self, obj, shape, lower):
        """The space above the ramp's sloping surface, moved `lower` mm down."""
        s0, length, depth = self.plane
        far = shape.BoundBox.DiagonalLength + abs(s0) + length + 20
        k = depth / length
        z = lambda s: -k * (s - s0) - lower
        x0, x1 = s0 - far, s0 + far
        side = Part.Face(Part.makePolygon([V(x0, 0, z(x0)), V(x1, 0, z(x1)), V(x1, 0, 5), V(x0, 0, 5), V(x0, 0, z(x0))]))
        space = side.translated(V(0, -far - abs(s0), 0)).extrude(V(0, 2 * (far + abs(s0)), 0))
        space.rotate(V(0, 0, 0), V(0, 0, 1), obj.RampDirection.Value)
        return space

    def trim_walls(self, walls):
        # A thin floor under the slope, FloorThickness thick at right angles to it, instead of a block.
        s0, length, depth = self.plane
        floor = self.floor
        drop = floor * math.hypot(length, depth) / length
        return walls.common(self.above_ramp(self.obj, walls, drop))

    def report(self, obj):
        slope = getattr(self, "slope", None)
        if slope is not None and abs(obj.RampSlope.Value - slope) > 1e-6:
            obj.RampSlope = slope


KINDS = {"Tool tray": ToolTray, "Finger scoop": FingerScoop, "Ramp": Ramp}


def is_profile(obj):
    """Something whose shape can be the outline of a tray."""
    if features.is_lid(obj) or features.is_bin(obj) or isinstance(getattr(obj, "Proxy", None), ToolTray):
        return False
    if obj.TypeId in ("PartDesign::Body", "App::Part", "App::Origin") or obj.TypeId.startswith("App::Origin"):
        return False
    shape = getattr(obj, "Shape", None)
    return shape is not None and not shape.isNull()


def lid_for_tray(doc, selection, profiles):
    """The selected lid, else the lid of the Body a profile is in, else the newest lid."""
    for obj in selection:
        if features.is_lid(obj):
            return obj
        if obj.TypeId == "PartDesign::Body" and lid_of_body(obj):
            return lid_of_body(obj)
    for profile in profiles:
        lid = lid_of_body(body_of(profile))
        if lid:
            return lid
    lids = [o for o in doc.Objects if features.is_lid(o)]
    return lids[-1] if lids else None


def body_for_lid(doc, lid):
    """The Body that starts from this lid, made if there is none."""
    for obj in doc.Objects:
        if obj.TypeId == "PartDesign::Body" and obj.BaseFeature == lid:
            return obj
    body = doc.addObject("PartDesign::Body", "LidWithTrays")
    body.Label = f"{lid.Label} with trays"
    body.BaseFeature = lid
    return body


def hole_outline(tray, body, lid):
    """A tray's hole seen from above, in the lid's own coordinates (without its floor)."""
    frame = lid_frame(body, lid)
    return tray.Proxy.hole_of(tray, flat_profile(tray.Profile, frame.inverse().multiply(body.Placement.inverse())))


def overlapped(new, body, lid):
    """The trays in this Body whose holes the new one overlaps, each with the overlapping area."""
    mine = hole_outline(new, body, lid)
    found = []
    for other in body.Group:
        if other is new or not isinstance(getattr(other, "Proxy", None), ToolTray) or other.Profile is None:
            continue
        try:
            common = mine.common(hole_outline(other, body, lid))
        except Exception:
            continue
        if common.Area > 0.01:
            found.append((other, common))
    return mine, found


def add_tray(doc, body, profile, kind=ToolTray):
    lid = lid_of_body(body)
    tray = body.newObject("PartDesign::FeaturePython", kind.__name__)
    kind(tray)
    tray.Profile = profile
    most = max_hang(lid) - tray.FloorThickness.Value
    tray.Depth = min(tray.Depth.Value, most)
    if kind is not ToolTray:
        # A scoop or ramp goes as deep as the tool hole it overlaps, and a ramp goes down towards it.
        try:
            mine, others = overlapped(tray, body, lid)
        except Exception:
            mine, others = None, []
        if others:
            tray.Depth = min(max(o.Depth.Value for o, _ in others), most)
            if kind is Ramp:
                target = max(others, key=lambda pair: pair[0].Depth.Value)[1]
                step = target.CenterOfMass - mine.CenterOfMass
                tray.RampDirection = math.degrees(math.atan2(step.y, step.x)) % 360
    if App.GuiUp:
        features.IconProvider(tray.ViewObject, {ToolTray: "tray.svg", FingerScoop: "scoop.svg", Ramp: "ramp.svg"}[kind])
        # Only the Body, the lid with its trays, stays in view: it replaces the lid.
        profile.Visibility = False
        lid.Visibility = False
        body.Visibility = True
    return tray
