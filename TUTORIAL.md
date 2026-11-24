# Corrugated Gridfinity: tutorial

This FreeCAD workbench makes **corrugated double-lip Gridfinity bins** in any size, plus
**reinforced lids** that snap into them. You type in the size and the part rebuilds itself.

![A 2 x 3 corrugated bin](docs/bin.png)

---

## 1. Install

1. **Close FreeCAD.**
2. Copy the whole folder with this file in it (named `CorrugatedGridfinity`; rename it if it is
   called something like `corrugated-gridfinity-main`) into FreeCAD's `Mod` folder:

   | FreeCAD install        | Mod folder                                                   |
   |------------------------|--------------------------------------------------------------|
   | Linux, Flatpak (26.3)  | `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v26-3/Mod/`     |
   | Linux, other           | `~/.local/share/FreeCAD/Mod/`                                |
   | Windows                | `%APPDATA%\FreeCAD\Mod\`                                     |
   | macOS                  | `~/Library/Application Support/FreeCAD/Mod/`                |

   Not sure where it is? In FreeCAD open the Python console (**View → Panels → Python console**)
   and type `App.getUserAppDataDir()`. The `Mod` folder is inside the folder it shows.
   Create `Mod` if it doesn't exist.

3. **Start FreeCAD.**

To update to a newer version later, replace the folder the same way and restart FreeCAD.

You can also install it with FreeCAD's Addon Manager; the [README](README.md#install) says how.

---

## 2. Open the workbench

Choose **Corrugated Gridfinity** in the workbench list at the top. New buttons appear:

![The workbench list and its two buttons](docs/toolbar.png)

| Button | What it adds |
|--------|--------------|
| Orange bin | **Corrugated bin** |
| Blue bar with two legs | **Reinforced lid** |
| Blue bar with a cup under it | **Tool tray**, see step 5 |
| Blue bar with a bowl under it | **Finger scoop**, see step 6 |
| Blue bar with a slope under it | **Ramp**, see step 6 |

The same commands are also in the **Corrugated Gridfinity** menu.

---

## 3. Make a bin

1. Click the **orange bin** button. A 2 x 3 bin, 3 units high, appears.
2. Click the bin in the tree on the left and open the **Data** tab below it.
3. Change the numbers under **Gridfinity size**:

![The bin's settings in the Data tab](docs/properties.png)

| Setting | Meaning |
|---------|---------|
| **x Grid Units** | Width in grid cells (one cell is 42 mm) |
| **y Grid Units** | Length in grid cells |
| **Height Units** | Height in 7 mm steps, 2 or more |
| **Generation Location** | Where the bin is placed, see step 7 |

The grey values under **Result (calculated)** show the real outer size in mm. You can't
change them; they follow the settings above.

---

## 4. Add a lid

1. Click the bin you want a lid for.
2. Click the **blue lid** button.

The lid snaps into the bin's lip at the right height:

![Bin with its lid](docs/bin_with_lid.png)

The lid **follows its bin**: change the bin's size or position and the lid changes with it.
That's why the lid's own size settings are greyed out. Change the bin, not the lid.

The ribs under the lid reach down to the floor of the bin, so the lid can carry weight:

![Underside of the lid](docs/lid_underside.png)

**Tips**
- If nothing is selected, the new lid goes on the newest bin that has no lid yet.
- Want a loose lid with its own size? Click the lid and empty its **Bin** setting. You can
  then set its size yourself. To put it on another bin, choose that bin in **Bin**.

---

## 5. Make a tray for your tools in the lid

A tool tray is a hole in the lid with walls and a floor around it, hanging under the lid, so
tools can lie in the lid.

![The lid from above, with two trays](docs/tray_top.png)

1. Draw the shape of the tray, seen from above, in a **closed sketch** on top of the lid:
   click the lid's top face, then **Sketch → Create sketch** (Sketcher workbench). You don't
   need a Body.
   - Or use a **SubShapeBinder** of something else, for example a 3D model of the tool.
     The tray then takes the outline of that model, seen from above.
2. Go back to **Corrugated Gridfinity**, select the sketch (or binder) and click the
   **Tool tray** button. You can select several sketches at once.
   The lid is then replaced by **ReinforcedLid with trays**: the same lid with your tray in it.
   The original lid and the sketch are hidden, not gone: the new one is built from them, so
   don't delete them. More trays go in the same "with trays" lid.
3. Click the new **ToolTray** in the tree and set it up in the **Data** tab:

| Setting | Meaning |
|---------|---------|
| **Profile** | The sketch or binder the tray is made from |
| **Profile Is** | **Hole** (the default): your shape is the hole, and the walls go around it. **Outside of the tray**: your shape is the outside of the walls. |
| **Depth** | How deep the hole is, measured from the top of the lid |
| **Wall Thickness** | Thickness of the walls |
| **Floor Thickness** | Thickness of the floor |
| **Remove Ribs Under Tray** | On: the lid's ribs stop at the tray's walls. Off: they carry on under the tray's floor. |
| **Print Friendly Floor** | On: the bottom of the hole slopes down like a roof, so the lid prints upside down with little or no support. See below. |
| **Ledge Width** | With a print-friendly floor: the flat edge the tool rests on, at **Depth** (1 mm by default) |
| **Overhang Angle** | With a print-friendly floor: how steep the slope is, measured from straight up. 45° suits most printers. |
| **Max Depth** (grey) | The deepest the hole can be, so the tray stays above the floor of the bin |

Edit the sketch any time and the tray changes with it.

**Several tools, each at its own depth.** Draw one sketch per tool (or per group of tools that
share a depth) and make a tray from each, in the same lid. Each tray has its own **Depth**.
Trays may touch or overlap: a tray never fills in another tray's hole, and where two holes
overlap the deeper one wins. A shallow wide tray with a deeper small one inside it gives a
stepped pocket, for example a finger grip next to the spot for a screwdriver tip.

**Printing upside down.** Lids print best flat with the top on the print bed. A flat floor
under a hole then has to be printed in mid-air and needs support. With **Print Friendly
Floor** on (the default for new trays), the hole goes straight down to **Depth**, leaves a
small ledge for the tool to rest on, and then narrows like a roof, so every layer rests on the
one below it. A wide hole needs a tall roof (about half its width); if the bin isn't deep
enough, the roof is cut off flat just above the bin's floor, which leaves a much smaller bridge
than a flat floor would. Holes that are narrower than two ledges keep a flat floor.

![Underneath: the trays hang down, the ribs run into them](docs/tray_underside.png)

**Editing further.** The "with trays" lid is a normal PartDesign Body, so you can add your own
features after the trays, for example a **Chamfer** on the top edges of a hole. The top of the
lid stays one smooth surface around the holes, so the chamfer goes all the way round.

**Ribs.** The lid's ribs are cut away inside the holes and stop at the tray walls. To
leave them out, click the lid (not the Body) and set **Ribs** to false. You can turn them
back on any time and they come back, still around your trays.

**Rib thickness.** Click the lid (not the Body) and set **Rib Thickness** (0.8 mm by default,
at most 5 mm). Thicker ribs make the lid stiffer.

**If a tray turns red** (an error), the Report view (**View → Panels → Report view**) says
why. Usually the tray is too deep for the bin's height, or it sticks out past the edge of
the lid.

**Moving and resizing.** The lid with trays follows the bin. Change the bin's size or move it
and the trays come along. Don't change **Generation Location** after making trays: the lid
shifts, but your sketch doesn't.

**Printing.** Export **ReinforcedLid with trays** instead of the lid.

---

## 6. Finger scoops and ramps

Two more buttons make it easier to get a tool out of its tray. Both work like the **Tool tray**
button: draw the shape in a sketch, select the sketch, click the button. They go in the same
"with trays" lid.

**Finger scoop** (blue bar with a bowl under it): a rounded hollow next to a tool, so you can
get a finger beside or under it.

1. Draw a circle that **overlaps the edge** of a tool's hole: half in the hole, half outside
   it. One sketch can hold several scoops.
   - Or draw a **slot** (Sketcher: **Create slot**, a stretched circle like a pill) for a
     longer finger groove, for example along the side of a long tool, or room for a thumb
     and a finger. Any other closed shape works too.
2. Select the sketch and click **Finger scoop**.

The scoop is as deep as the tool's hole. Set **Depth** to make it shallower: it then becomes a
notch in the hole's edge, and the tool's hole keeps its own depth. With **Print Friendly
Floor** on, the bowl ends in a 45° point instead of a round bottom, so it prints upside down
without support.

**Ramp** (blue bar with a slope): a slope from the top of the lid down to the floor of a
tool's hole. Push the tool towards the ramp: its end slides up the slope and the other end
lifts out of the hole, so you can pick it up.

1. Draw a shape (usually a rectangle as wide as the tool) at one end of a tool's hole,
   **overlapping** it a little.
2. Select the sketch and click **Ramp**.

The ramp goes down towards the tool by itself and reaches the floor of the tool's hole
exactly where it meets it, so the tool doesn't catch on a step. To point it another way, set
**Ramp Direction** (0 = right, 90 = back, 180 = left, 270 = front). **Ramp Slope** (grey)
shows how steep it is. A longer ramp is gentler, but printed upside down, a ramp flatter than
about 45° needs support under it.

| Push the tool towards the ramp... | ...its end slides up and the other end lifts out |
|:---:|:---:|
| ![The tool in its hole, pushed towards the ramp](docs/ramp_before.png) | ![The tool slid up the ramp](docs/ramp_after.png) |

![A lid with a finger scoop beside one tool and a ramp at the end of another](docs/scoop_ramp_overview.png)

**Scoop or ramp?** A ramp only helps if the tool can slide in a straight line towards it
without getting stuck on its own hole: straight or simply tapered tools such as bits, pens,
rulers, feeler gauges or a screwdriver lying flat. For irregular tools, use finger scoops,
for example one on each side so you can pinch the tool.

---

## 7. Choose where the bin is placed

**Generation Location** has two choices. The red line is the X axis, the green line the Y axis.

| Centered at origin (default) | Positive from origin |
|:---:|:---:|
| ![Centered at origin](docs/centered.png) | ![Positive from origin](docs/positive.png) |
| The middle of the bin is on the origin. | The corner of the grid is on the origin; the bin grows to the right and up. Use this to line up with the Gridfinity workbench's baseplates. |

A lid on a bin always uses the same choice as its bin.

---

## 8. Print it

1. Click the bin (or the lid) in the tree.
2. **File → Export…** and choose **STL** or **3MF**.
3. Open the file in your slicer.

**Tip for lids:** print them upside down, with the top of the lid on the print bed. With
**Print Friendly Floor** on, trays and finger scoops then need little or no support. Ramps
flatter than about 45° do need support.

---

## Good to know

- **Files need the workbench to change size.** Someone without it can still open and see your
  parts, but can't change their size.
- **Lids are checked against height 3 only.** The original lid design only came in height 3.
  Other heights are calculated, so it's worth printing a test lid first.
- **A 1 x 1 lid has no ribs.** It has no cell borders to put them on.
- **Lids from version 0.4** keep their shape when you open them: the new tray settings
  (**Print Friendly Floor**, **Remove Ribs Under Tray**) start switched off for them. Switch
  them on per tray.
- **Sloped floors and scoops use a helper.** The shapes are made in a hidden copy of FreeCAD
  (FreeCADCmd, which comes with FreeCAD). If it can't be found, or a shape fails there, the
  floor is made of small flat steps instead of a smooth slope.
- **Files made with version 0.2 or older:** their parts may shift once when you open them,
  because they used a different way of placing the bin.
