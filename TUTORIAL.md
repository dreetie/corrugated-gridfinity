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
| **Generation Location** | Where the bin is placed, see step 5 |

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
| **Max Depth** (grey) | The deepest the hole can be, so the tray stays above the floor of the bin |

Edit the sketch any time and the tray changes with it.

![Underneath: the trays hang down, the ribs run into them](docs/tray_underside.png)

**Ribs.** The lid's ribs are cut away inside the holes and join up with the tray walls. To
leave them out, click the lid (not the Body) and set **Ribs** to false. You can turn them
back on any time and they come back, still around your trays.

**If a tray turns red** (an error), the Report view (**View → Panels → Report view**) says
why. Usually the tray is too deep for the bin's height, or it sticks out past the edge of
the lid.

**Moving and resizing.** The lid with trays follows the bin. Change the bin's size or move it
and the trays come along. Don't change **Generation Location** after making trays: the lid
shifts, but your sketch doesn't.

**Printing.** Export **ReinforcedLid with trays** instead of the lid.

---

## 6. Choose where the bin is placed

**Generation Location** has two choices. The red line is the X axis, the green line the Y axis.

| Centered at origin (default) | Positive from origin |
|:---:|:---:|
| ![Centered at origin](docs/centered.png) | ![Positive from origin](docs/positive.png) |
| The middle of the bin is on the origin. | The corner of the grid is on the origin; the bin grows to the right and up. Use this to line up with the Gridfinity workbench's baseplates. |

A lid on a bin always uses the same choice as its bin.

---

## 7. Print it

1. Click the bin (or the lid) in the tree.
2. **File → Export…** and choose **STL** or **3MF**.
3. Open the file in your slicer.

---

## Good to know

- **Files need the workbench to change size.** Someone without it can still open and see your
  parts, but can't change their size.
- **Lids are checked against height 3 only.** The original lid design only came in height 3.
  Other heights are calculated, so it's worth printing a test lid first.
- **A 1 x 1 lid has no ribs.** It has no cell borders to put them on.
- **Files made with version 0.2 or older:** their parts may shift once when you open them,
  because they used a different way of placing the bin.
