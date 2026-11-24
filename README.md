# Corrugated Gridfinity

A FreeCAD workbench with parametric parts:

- **Corrugated bin**: a double-lip corrugated Gridfinity bin.
- **Reinforced lid**: an insert lid that snaps into the bin of the same size.
- **Tool tray**: a pocket for tools that hangs under a lid, made from a sketch.

New here? Read the step-by-step [tutorial with screenshots](TUTORIAL.md).

## Install

**With the Addon Manager:** in FreeCAD open **Edit → Preferences → Addon Manager**, add
`https://github.com/dreetie/corrugated-gridfinity` with branch `main` under
**Custom repositories**, then install **Corrugated Gridfinity** from **Tools → Addon manager**
and restart FreeCAD.

**By hand:** download this repository as a zip, unzip it, rename the folder to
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

The lid's ribs are cut away inside a hole and run into the tray walls. The lid's `Ribs`
property turns them off or on at any time. A tray is refused (shown in red) when it goes deeper
than the bin's floor ridge or sticks out past the lid.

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

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).
