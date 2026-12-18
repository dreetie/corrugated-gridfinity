# Corrugated Gridfinity

A FreeCAD workbench with parametric parts:

- **Corrugated bin**: a double-lip corrugated Gridfinity bin.
- **Reinforced lid**: an insert lid that snaps into the bin of the same size.
- **Tool tray**: a pocket for tools that hangs under a lid, made from a sketch.
- **Finger scoop** and **Ramp**: a rounded hollow or a slope next to a tool's pocket, to get the tool out.

The bin and lid are based on [Double Lip Corrugated Gridfinity Light Bins](https://thangs.com/designer/ImprovedByDesign/3d-model/Double%20Lip%20Corrugated%20Gridfinity%20Light%20Bins-1113946) and
[Blank Insert Lids](https://thangs.com/designer/ImprovedByDesign/3d-model/Blank%20Insert%20Lids-1118341) by **ImprovedByDesign**. See [Credits](#credits).

New here? Read the step-by-step [tutorial with screenshots](TUTORIAL.md).

## Install

**With the Addon Manager:** in FreeCAD open **Edit → Preferences → Addon Manager**, add
`https://github.com/dreetie/corrugated-gridfinity` with branch `main` under
**Custom repositories**, then install **Corrugated Gridfinity** from **Tools → Addon manager**
and restart FreeCAD.

**By hand:** download this repository as a zip, or from the releases page, unzip it, rename the folder to
`CorrugatedGridfinity`, put it in FreeCAD's `Mod` folder and restart FreeCAD. The
[tutorial](TUTORIAL.md#1-install) lists where the `Mod` folder is.

## Use

1. Choose **Corrugated Gridfinity** in the workbench list.
2. Click a button in the toolbar to add a bin or a lid.
3. Select it, and change `xGridUnits`, `yGridUnits` and `HeightUnits` in the Data tab.

A new lid goes on the selected bin, or on the newest bin that has no lid yet. It then follows
that bin's size and position, so change the bin and not the lid. To set a lid's size and
position by hand, empty its `Bin` property. To put it on another bin, choose that bin there.

Files that contain these parts need this workbench to change size. Without it the shape
still shows, but it will not update.

## Tool trays

Select a closed sketch or a SubShapeBinder and click **Tool tray**. The tray hangs under the
lid: walls and a floor around a hole that starts at the top of the lid. The first tray puts
the lid in a PartDesign Body labelled `<lid> with trays` and hides the lid; export that Body to print. In the
tray's Data tab, `ProfileIs` says whether the shape is the hole (the default) or the outside of the walls,
and `Depth`, `WallThickness` and `FloorThickness` set its size. A binder of a 3D solid uses
that solid's outline seen from above.

Several trays can share a lid, each from its own sketch with its own `Depth`. They may touch
or overlap: a later tray re-cuts the holes of the trays before it, so the deeper hole wins.

`PrintFriendlyFloor` (off by default) is for printing the lid upside down: below `Depth` and
a `LedgeWidth` ledge, the hole narrows like a roof at `OverhangAngle` from vertical, so it needs
little or no support. The roof is cut off flat where it would reach the bin's floor ridge.

The lid's ribs are cut away inside a hole and, with `RemoveRibsUnderTray`, stop at the tray's walls. The lid's `Ribs`
property turns them off or on at any time, and `RibThickness` (0.8 mm, up to 5 mm) sets how thick they are. A tray is refused (shown in red) when it goes deeper
than the bin's floor ridge or sticks out past the lid.

## Finger scoops and ramps

**Finger scoop** and **Ramp** work like **Tool tray** (a sketch, in the same Body) and share its
settings. A scoop is a bowl from the top of the lid down to `Depth` (a 45° point at the bottom
with `PrintFriendlyFloor`). A ramp's bottom slopes from the top of the lid down towards
`RampDirection`, reaching `Depth` where it meets a tool tray's hole. Both default to the depth of
the tool tray they overlap, and a new ramp points at that tray. `RampSlope` shows its angle.

OCC's sweep (`makeEvolved`), used for sloped floors and non-round scoops, can crash FreeCAD on some
shapes, so it runs in a separate `FreeCADCmd` process; round scoops are revolved instead. If that
fails, the floor falls back to small flat steps.

## Positions

`GenerationLocation` in the Data tab sets where a part is placed:

- **Centered at origin** (the default): the middle of the whole part is on the origin.
- **Positive from origin**: the corner of the grid is on the origin and the part extends
  along +X and +Y, like the Gridfinity workbench's baseplates. The bin's outer wall is then
  0.25 mm from the origin.

The bottom of the bin's feet is at Z=0. A lid with a `Bin` uses that bin's `GenerationLocation`
and sits in its lip, with its top `HeightUnits` x 7 mm above the bottom of the feet. A lid
without a `Bin` has its top at Z=0.

Parts saved with version 0.2 or older had their first cell centred on the origin. They move to
**Centered at origin** the next time they rebuild.

## Parametric parts without the workbench

`parametric-parts/` has the bin and the lid as plain PartDesign Bodies, for use without this
workbench. Their size is set by the `xGridUnits`, `yGridUnits` and `HeightUnits` properties of
the Body. They don't have the lid-follows-bin link or tool trays.

## Accuracy

Dimensions were measured from the STEP files of the bin and the lid. The lid's STEP files
only cover height 3; other lid heights use a rib depth of `HeightUnits` x 7 mm - 5.55 mm.
A 1x1 lid has no ribs and no STEP file to compare with.

## Credits

- **Design**: by [ImprovedByDesign](https://thangs.com/designer/ImprovedByDesign) on Thangs.
  - The corrugated double-lip bin is based on
    [Double Lip Corrugated Gridfinity Light Bins](https://thangs.com/designer/ImprovedByDesign/3d-model/Double%20Lip%20Corrugated%20Gridfinity%20Light%20Bins-1113946).
  - The reinforced lid is based on [Blank Insert Lids](https://thangs.com/designer/ImprovedByDesign/3d-model/Blank%20Insert%20Lids-1118341).

  This workbench rebuilds those designs as parametric FreeCAD parts, from measurements of the
  original STEP files. Please support the original designer.
- **Gridfinity**: the Gridfinity system was created by Zack Freedman.

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
