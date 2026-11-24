"""Runs OCC's sweep (makeEvolved) in a separate FreeCADCmd, started by tray.evolved_under.

makeEvolved sometimes crashes (segfaults) on curved profiles or outlines. In its own process
such a crash only ends this process; FreeCAD itself, with the user's unsaved work, stays up.
The file names come in the environment variable CORRUGATED_GRIDFINITY_EVOLVE as
"face.brep|profile.brep|result.brep" (FreeCADCmd would try to open file names given as arguments).
"""
import os

import Part

face_path, profile_path, result_path = os.environ["CORRUGATED_GRIDFINITY_EVOLVE"].split("|")
face = Part.read(face_path).Faces[0]
profile = Part.read(profile_path).Wires[0]
solid = face.makeEvolved(Profile=profile, Join=0, AxeProf=True, Solid=True, ProfOnSpine=False)
# Repairs happen after reading it back in (tray.repaired): repairs don't survive a .brep file.
solid.exportBrep(result_path)
