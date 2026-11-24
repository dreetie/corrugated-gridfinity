"""FreeCAD runs this file when it starts, which adds the workbench to its list."""
from pathlib import Path

import FreeCADGui as Gui


class CorrugatedGridfinityWorkbench(Gui.Workbench):
    MenuText = "Corrugated Gridfinity"
    ToolTip = "Parametric corrugated Gridfinity bins and reinforced lids"
    Icon = str(Path(__file__).parent / "icons" / "workbench.svg")

    def Initialize(self):
        from . import commands
        names = list(commands.COMMANDS)
        for name, command in commands.COMMANDS.items():
            Gui.addCommand(name, command)
        self.appendToolbar("Corrugated Gridfinity", names)
        self.appendMenu("Corrugated Gridfinity", names)

    def GetClassName(self):
        return "Gui::PythonWorkbench"


Gui.addWorkbench(CorrugatedGridfinityWorkbench())
