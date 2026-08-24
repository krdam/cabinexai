"""Coordinate systems (millimetres, right-handed).

Global assembly CS
------------------
Origin: assembly origin (typically floor, front-left of the bounding box).
+X: width (to the right when facing the furniture)
+Y: depth (toward the back)
+Z: height (up)

Part manufacturing CS
---------------------
Independent of assembly placement. Origin is the lower-left corner of Face A
of the blank. Axes do not move when the part is translated in the assembly.

+X_mfg: along part Length
+Y_mfg: along part Width
+Z_mfg: along Thickness, pointing out of Face A

Face A: the +Z_mfg face of the panel (decor / outside by convention)
Face B: the -Z_mfg face
Edges in manufacturing CS: Left (X=0), Right (X=Length), Bottom (Y=0), Top (Y=Width)

Part transform in the Project Model
-----------------------------------
position (x, y, z) is the geometric centre of the panel in global CS.
rotation (rx, ry, rz) is Euler XYZ in degrees, applied to the local axes
where local X = Length, local Y = Width, local Z = Thickness.
"""

UNIT = "mm"
GLOBAL_AXES = {"origin": (0.0, 0.0, 0.0), "x": "width+", "y": "depth+", "z": "height+"}
