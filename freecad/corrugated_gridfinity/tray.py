"""Tool trays: a pocket for tools that hangs under a lid, made from one sketch or SubShapeBinder.

A tray is a feature in a PartDesign Body that starts from a lid (the lid is the Body's base
feature), so it follows the lid, and the user can add their own PartDesign features around it.
It adds the tray's walls and floor and then cuts its hole, which also cuts away the lid's ribs
inside the hole.
"""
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

    def execute(self, obj):
        body = body_of(obj)
        lid = lid_of_body(body)
        if lid is None:
            raise ValueError("A tool tray must be in a Body that starts from a reinforced lid.")
        base = obj.BaseFeature.Shape if obj.BaseFeature else None
        if base is None or base.isNull():
            raise ValueError("The tool tray has nothing to build on.")
        if obj.Profile is None:
            raise ValueError("Choose a sketch or SubShapeBinder in Profile.")

        depth, wall, floor = obj.Depth.Value, obj.WallThickness.Value, obj.FloorThickness.Value
        limit = max_hang(lid)
        obj.MaxDepth = max(limit - floor, 0)
        if wall <= 0 or floor <= 0 or depth <= 0:
            raise ValueError("Depth, wall thickness and floor thickness must be more than 0.")
        if depth + floor > limit + 1e-6:
            raise ValueError(f"The tray is too deep: depth + floor is {depth + floor:.2f} mm, but only "
                             f"{limit:.2f} mm fits above the bin's floor. Make Depth at most {limit - floor:.2f} mm.")

        frame = lid_frame(body, lid)
        profile = flat_profile(obj.Profile, frame.inverse().multiply(body.Placement.inverse()))
        if obj.ProfileIs == "Hole":
            hole, outer = profile, profile.makeOffset2D(wall)
        else:
            outer = profile
            try:
                hole = profile.makeOffset2D(-wall)
            except Part.OCCError:
                hole = None
            if hole is None or hole.isNull() or hole.Area < 1e-6:
                raise ValueError("The shape is too small for walls this thick.")

        corner = -21 + geometry.PLATE_INSET
        plate = Part.Face(geometry.rounded_rect(corner, corner, 42 * lid.xGridUnits - 2 * geometry.PLATE_INSET,
                                                42 * lid.yGridUnits - 2 * geometry.PLATE_INSET, geometry.LID_CORNER))
        if outer.cut(plate).Area > 0.01:
            raise ValueError("The tray sticks out past the edge of the lid. Make the shape smaller or move it.")

        walls = outer.extrude(V(0, 0, -(depth + floor)))
        cutter = hole.translated(V(0, 0, 1)).extrude(V(0, 0, -(depth + 1)))
        for tool in (walls, cutter):
            tool.Placement = frame.multiply(tool.Placement)
        obj.Shape = base.fuse(walls).cut(cutter).removeSplitter()

    def dumps(self):
        return None

    def loads(self, state):
        return None

    __getstate__ = dumps
    __setstate__ = loads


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


def add_tray(doc, body, profile):
    lid = lid_of_body(body)
    tray = body.newObject("PartDesign::FeaturePython", "ToolTray")
    ToolTray(tray)
    tray.Profile = profile
    tray.Depth = min(10, max_hang(lid) - tray.FloorThickness.Value)
    if App.GuiUp:
        features.IconProvider(tray.ViewObject, "tray.svg")
        # Only the Body, the lid with its trays, stays in view: it replaces the lid.
        profile.Visibility = False
        lid.Visibility = False
        body.Visibility = True
    return tray
