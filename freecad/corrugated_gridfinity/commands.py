"""What happens when a button is pressed."""
from pathlib import Path

import FreeCAD as App
import FreeCADGui as Gui

from . import features, tray

ICONS = Path(__file__).parent / "icons"


class CreatePart:
    def __init__(self, kind, name, icon, menu_text, tip):
        self.kind, self.name, self.icon, self.menu_text, self.tip = kind, name, icon, menu_text, tip

    def GetResources(self):
        return {"Pixmap": str(ICONS / self.icon), "MenuText": self.menu_text, "ToolTip": self.tip}

    def IsActive(self):
        return True

    def Activated(self):
        doc = App.ActiveDocument or App.newDocument()
        doc.openTransaction(self.menu_text)
        selection = Gui.Selection.getSelection(doc.Name)
        link = None
        if self.kind is features.ReinforcedLid:
            link = features.bin_for_new_lid(doc, selection)
        obj = features.create(doc, self.kind, self.name, self.icon, link)
        doc.commitTransaction()
        Gui.Selection.clearSelection()
        Gui.Selection.addSelection(obj)
        if Gui.ActiveDocument and Gui.ActiveDocument.ActiveView:
            Gui.ActiveDocument.ActiveView.fitAll()


class AddTray:
    def GetResources(self):
        return {"Pixmap": str(ICONS / "tray.svg"), "MenuText": "Tool tray",
                "ToolTip": "Select a closed sketch or a SubShapeBinder and click this. It makes a tray for tools "
                           "under the lid, with walls and a floor. Its size settings are in the tray's Data tab."}

    def IsActive(self):
        return App.ActiveDocument is not None

    def Activated(self):
        doc = App.ActiveDocument
        selection = Gui.Selection.getSelection(doc.Name)
        profiles = [o for o in selection if tray.is_profile(o)]
        if not profiles:
            return tell("Select a closed sketch or a SubShapeBinder first (hold Ctrl to also select a lid).")
        lid = tray.lid_for_tray(doc, selection, profiles)
        if lid is None:
            return tell("Add a reinforced lid first. The tray hangs under a lid.")
        doc.openTransaction("Tool tray")
        body = tray.body_for_lid(doc, lid)
        made = [tray.add_tray(doc, body, p) for p in profiles]
        doc.recompute()
        doc.commitTransaction()
        Gui.Selection.clearSelection()
        Gui.Selection.addSelection(made[-1])
        broken = [t.Label for t in made if "Invalid" in t.State or "Error" in t.State]
        if broken:
            tell(f"{', '.join(broken)} could not be made. The Report view says why.")


def tell(message):
    from PySide import QtGui
    QtGui.QMessageBox.information(Gui.getMainWindow(), "Corrugated Gridfinity", message)


COMMANDS = {
    "CorrugatedGridfinity_Bin": CreatePart(
        features.CorrugatedBin, "CorrugatedBin", "bin.svg", "Corrugated bin",
        "Adds a corrugated double-lip bin. Set its size under Gridfinity size in the Data tab."),
    "CorrugatedGridfinity_Lid": CreatePart(
        features.ReinforcedLid, "ReinforcedLid", "lid.svg", "Reinforced lid",
        "Adds a reinforced insert lid to the selected bin, or to the newest bin without a lid. "
        "The lid follows that bin's size and position."),
    "CorrugatedGridfinity_Tray": AddTray(),
}
