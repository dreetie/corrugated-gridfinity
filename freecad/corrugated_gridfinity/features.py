"""The objects that appear in a document. Each one rebuilds its shape when its size changes."""
import FreeCAD as App

from . import geometry

GROUP = "Gridfinity size"
RESULT = "Result (calculated)"
FOLLOWED = ("xGridUnits", "yGridUnits", "HeightUnits", "GenerationLocation", "Placement")
LOCATIONS = ["Centered at origin", "Positive from origin"]
MAX_RIB = 5.0      # a sanity limit: ribs this thick still clear the bin, but add weight for little gain


def offset(x, y, location):
    """How far to move a shape that was built with its first cell centred on the origin."""
    if location == "Positive from origin":
        return App.Vector(21, 21, 0)                    # corner of the grid on the origin
    return App.Vector(-(x - 1) * 21, -(y - 1) * 21, 0)  # middle of the whole grid on the origin


class SizedPart:
    """Base for a part with a grid size. Subclasses give its shape and calculated values."""

    height_tip = ""
    default_size = (2, 3, 3)

    def __init__(self, obj):
        obj.Proxy = self
        x, y, h = self.default_size
        obj.addProperty("App::PropertyIntegerConstraint", "xGridUnits", GROUP, "Width in grid cells")
        obj.addProperty("App::PropertyIntegerConstraint", "yGridUnits", GROUP, "Length in grid cells")
        obj.addProperty("App::PropertyIntegerConstraint", "HeightUnits", GROUP, self.height_tip)
        obj.xGridUnits = (x, 1, 50, 1)
        obj.yGridUnits = (y, 1, 50, 1)
        obj.HeightUnits = (h, 2, 100, 1)
        for prop in ("xGridUnits", "yGridUnits", "HeightUnits"):
            obj.setPropertyStatus(prop, "CopyOnChange")    # lets an App::Link have its own size
        for prop, tip in self.results():
            obj.addProperty("App::PropertyLength", prop, RESULT, tip)
            obj.setPropertyStatus(prop, "ReadOnly")
        self.add_newer_properties(obj)

    def add_newer_properties(self, obj):
        """Also runs on opening a file, which may have been saved by an older version."""
        if not hasattr(obj, "BuiltSize"):
            obj.addProperty("App::PropertyString", "BuiltSize", "Internal", "The size the current shape was built for")
            obj.setEditorMode("BuiltSize", 2)
        if not hasattr(obj, "GenerationLocation"):
            obj.addProperty("App::PropertyEnumeration", "GenerationLocation", GROUP,
                            "Where the part is placed: with its middle or with its grid corner on the origin")
            obj.GenerationLocation = LOCATIONS
            obj.GenerationLocation = LOCATIONS[0]

    def onDocumentRestored(self, obj):
        self.add_newer_properties(obj)

    def results(self):
        return []

    def values(self, obj, x, y, h):
        return {}

    def shape(self, obj, x, y, h):
        raise NotImplementedError

    def variant(self, obj):
        """Anything besides the size that changes the shape."""
        return ""

    def before_build(self, obj):
        """Lets a part take over its size or position from another object."""

    def execute(self, obj):
        self.before_build(obj)
        x, y, h = obj.xGridUnits, obj.yGridUnits, obj.HeightUnits
        location = obj.GenerationLocation
        size = f"{x}x{y}x{h} {location}{self.variant(obj)}"
        if obj.Shape.isNull() or obj.BuiltSize != size:    # moving a part needs no rebuild
            for prop, value in self.values(obj, x, y, h).items():
                setattr(obj, prop, value)
            placement = obj.Placement
            shape = self.shape(obj, x, y, h)
            move = App.Matrix()
            move.move(offset(x, y, location))
            shape.transformShape(move, True)    # moves the geometry itself, not just its placement
            obj.Shape = shape
            obj.Placement = placement       # setting a shape would otherwise move the object back
            obj.BuiltSize = size
        self.after_build(obj)

    def after_build(self, obj):
        """Lets a part pass its position on to objects that use it."""

    def dumps(self):
        return None

    def loads(self, state):
        return None

    # Older FreeCAD versions use these two names instead.
    __getstate__ = dumps
    __setstate__ = loads


class CorrugatedBin(SizedPart):
    height_tip = "Height in 7 mm units, 2 or more"
    default_size = (2, 3, 3)

    def results(self):
        return [("xTotalWidth", "Outer width"), ("yTotalWidth", "Outer length"),
                ("TotalHeight", "Height including the lip")]

    def values(self, obj, x, y, h):
        return {"xTotalWidth": 42 * x - 0.5, "yTotalWidth": 42 * y - 0.5, "TotalHeight": 7 * h + 3.8}

    def shape(self, obj, x, y, h):
        return geometry.make_bin(x, y, h)


class ReinforcedLid(SizedPart):
    height_tip = "Height of the bin this lid fits, in 7 mm units"
    default_size = (2, 3, 3)

    def results(self):
        return [("xTotalWidth", "Plate width, without the snap ridges"),
                ("yTotalWidth", "Plate length, without the snap ridges"),
                ("RibDepth", "From the top of the lid to the bottom of the ribs")]

    def values(self, obj, x, y, h):
        ribbed = self.has_ribs(obj) and (x > 1 or y > 1)
        return {"xTotalWidth": 42 * x - 6, "yTotalWidth": 42 * y - 6,
                "RibDepth": (7 * h - geometry.FLOOR_RIDGE) if ribbed else geometry.THICKNESS}

    def shape(self, obj, x, y, h):
        return geometry.make_lid(x, y, h, self.has_ribs(obj), self.rib_width(obj))

    def variant(self, obj):
        return f" ribs {self.rib_width(obj):g}" if self.has_ribs(obj) else " no ribs"

    @staticmethod
    def rib_width(obj):
        width = getattr(obj, "RibThickness", None)
        width = geometry.RIB_WIDTH if width is None else width.Value
        if not 0 < width <= MAX_RIB:
            raise ValueError(f"RibThickness must be more than 0 and at most {MAX_RIB:g} mm.")
        return width

    @staticmethod
    def has_ribs(obj):
        return getattr(obj, "Ribs", True)

    def add_newer_properties(self, obj):
        super().add_newer_properties(obj)
        if not hasattr(obj, "Bin"):
            obj.addProperty("App::PropertyLink", "Bin", GROUP,
                            "The bin this lid sits in. It follows that bin's size and position. "
                            "Empty the field to set the size and position by hand.")
        if not hasattr(obj, "Ribs"):
            obj.addProperty("App::PropertyBool", "Ribs", GROUP,
                            "Ribs under the lid. Tool trays cut through them, so they can be turned on or off at any time.")
            obj.Ribs = True
        if not hasattr(obj, "RibThickness"):
            obj.addProperty("App::PropertyLength", "RibThickness", GROUP,
                            f"Thickness of the ribs under the lid, at most {MAX_RIB:g} mm. "
                            "0.8 mm is the original design; thicker makes the lid stiffer.")
            obj.RibThickness = geometry.RIB_WIDTH
        self.lock_followed_properties(obj)

    def lock_followed_properties(self, obj):
        mode = 1 if self.bin_of(obj) else 0
        for prop in FOLLOWED:
            obj.setEditorMode(prop, mode)

    def onChanged(self, obj, prop):
        if prop == "Bin":
            self.lock_followed_properties(obj)

    @staticmethod
    def bin_of(obj):
        linked = getattr(obj, "Bin", None)
        return linked if linked is not None and hasattr(linked, "HeightUnits") else None

    def before_build(self, obj):
        self.add_newer_properties(obj)
        linked = self.bin_of(obj)
        if linked is None:
            return
        for prop in FOLLOWED[:-1]:
            if getattr(obj, prop) != getattr(linked, prop):
                setattr(obj, prop, getattr(linked, prop))
        seat = App.Placement(App.Vector(0, 0, 7 * linked.HeightUnits), App.Rotation())
        obj.Placement = linked.Placement.multiply(seat)

    def after_build(self, obj):
        # A PartDesign Body that starts from this lid keeps the lid's position from when it was made.
        # Moving it along lets the Body (with its tool trays) follow the lid.
        for user in obj.InList:
            if user.TypeId == "PartDesign::FeatureBase" and user.BaseFeature == obj \
                    and not user.Placement.isSame(obj.Placement, 1e-9):
                user.Placement = obj.Placement


class IconProvider:
    """Gives an object its icon in the tree. Only used when FreeCAD runs with its window."""

    def __init__(self, vobj, icon):
        vobj.Proxy = self
        self.icon = icon

    def attach(self, vobj):
        self.vobj = vobj

    def getIcon(self):
        from pathlib import Path
        return str(Path(__file__).parent / "icons" / (self.icon or "workbench.svg"))

    def dumps(self):
        return {"icon": self.icon}

    def loads(self, state):
        self.icon = state["icon"] if state else None

    __getstate__ = dumps
    __setstate__ = loads


def create(doc, kind, name, icon, link=None):
    """Adds a part. A lid's link is its bin."""
    obj = doc.addObject("Part::FeaturePython", name)
    kind(obj)
    if App.GuiUp:
        IconProvider(obj.ViewObject, icon)
    if link is not None:
        obj.Bin = link
    doc.recompute()
    return obj


def is_lid(obj):
    return isinstance(getattr(obj, "Proxy", None), ReinforcedLid)


def is_bin(obj):
    return hasattr(obj, "HeightUnits") and not is_lid(obj)


def bin_for_new_lid(doc, selection):
    """The selected bin, or else the newest bin that has no lid yet."""
    for obj in selection:
        if is_bin(obj):
            return obj
    taken = [o.Bin for o in doc.Objects if is_lid(o)]
    free = [o for o in doc.Objects if is_bin(o) and o not in taken]
    return free[-1] if free else None

