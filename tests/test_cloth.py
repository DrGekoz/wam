#!/usr/bin/env python3
"""Clothing: fitted separate garments + pins taken from the body itself.

    python3 tests/test_cloth.py

The contract the cloth generator owes the rest of the pipeline:

* a garment is its own mesh — the outfit vertex array never aliases the body,
  and the body's triangles are unchanged by adding an outfit;
* the garment is fitted: every vertex sits outside the covered body surface,
  at a clearance that stays in the authored band, with a regular quad grid
  (rows x cols) that a solver can simulate;
* pins are the body's own skin weights at the nearest covered vertex, marked
  in vertex colour red (the Unity tinyNeDO pin mask), and they bind to real
  bones on the right side;
* the Unity manifest is in Unity space (mirrored X, reversed winding, metres)
  and every pin names a bone and a position.
"""
import json
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wam import cloth as wcloth  # noqa: E402
from wam import mesh as wmesh  # noqa: E402
from wam import parser as wparser  # noqa: E402
from wam import skeleton as wskel  # noqa: E402

fails = []
TOTAL = 0


def check(label, cond, detail=""):
    global TOTAL
    TOTAL += 1
    print(("PASS  " if cond else "FAIL  ") + label
          + ("\n        " + detail if detail and not cond else ""))
    if not cond:
        fails.append(label)


MODEL = """model cloth_probe
  height 1.8
  style chunky

palette
  skin #b9795a
  cloth #7a2f2c
  cloth2 #3b4a63

skeleton
  root pelvis at 0.46
  bone spine parent=pelvis dir=up len=0.09
  bone chest parent=spine dir=up len=0.15
  bone neck parent=chest dir=up len=0.05
  bone head parent=neck dir=up len=0.13
  mirror
    bone upper_arm parent=chest at=0.92 side=0.175 dir=down tilt=30 len=0.14
    bone forearm parent=upper_arm dir=down tilt=20 len=0.13
    bone hand parent=forearm dir=down tilt=12 len=0.06
    bone thigh parent=pelvis side=0.09 dir=down len=0.21
    bone shin parent=thigh dir=down len=0.18
    bone foot parent=shin dir=fwd len=0.10
  end
end

parts
  loft torso bones=pelvis..chest material=skin
    ring 0.00 w=0.29 d=0.23
    ring 0.25 w=0.28 d=0.22
    ring 0.65 w=0.34 d=0.25
    ring 0.88 w=0.35 d=0.23
    ring 1.00 w=0.20 d=0.18
    cap start=dome end=none
  loft neck bones=neck..neck material=skin continues=torso
    ring 0.00 w=0.20 d=0.18
    ring 1.00 w=0.115 d=0.11
    cap end=none
  loft head bones=head..head material=skin continues=neck
    ring 0.00 w=0.115 d=0.11
    ring 0.35 w=0.26 d=0.25
    ring 0.75 w=0.24 d=0.24
    ring 1.00 w=0.10 d=0.10
    cap end=dome
  mirror
    loft arm bones=upper_arm..forearm material=skin
      ring 0.00 w=0.115 d=0.115
      ring 1.00 w=0.066 d=0.066
      cap start=dome end=none
    loft hand bones=hand..hand material=skin continues=arm
      ring 0.00 w=0.066 d=0.066
      ring 1.00 w=0.06 d=0.042
      cap end=dome
    loft leg bones=thigh..shin material=skin
      ring 0.00 w=0.135 d=0.14
      ring 1.00 w=0.094 d=0.10
      cap start=dome end=flat
    loft foot bones=foot..foot material=skin
      ring 0.00 w=0.10 d=0.125
      ring 1.00 w=0.085 d=0.065
      cap start=flat end=dome
  end
end

clothing
  outfit working
    fabric stretch=28 shear=28 bend=1.3 wind=1.0
    piece tunic cover=torso top=0.695 bottom=0.48 rows=10 cols=20 clearance=0.014 material=cloth pins=top:2
    piece sleeve cover=arm bones=upper_arm..forearm t0=0.0 t1=0.95 rows=8 cols=12 clearance=0.012 material=cloth pins=top:2 mirror
    piece trouser cover=leg bones=thigh..shin t0=0.05 t1=0.92 rows=8 cols=12 clearance=0.012 material=cloth2 pins=top:1 mirror
  end
  outfit open_coat
    piece coat cover=torso+leg top=0.695 bottom=0.36 rows=12 cols=24 clearance=0.020 material=cloth pins=top:2
  end
end

unity
  pins auto
  substeps=1 iterations=4 gravity=9.81 damping=1.2 wind=1.0
end
"""

model = wparser.parse(MODEL)
bones, order = wskel.solve(model)
mesh = wmesh.build(model, bones)
V_body, T_body, _ = mesh.arrays()
body_before = V_body.copy()

outfits = wcloth.build_outfits(model, bones, mesh)
V_after, T_after, _ = mesh.arrays()

check("outfits generated", [o["name"] for o in outfits] == ["working", "open_coat"],
      repr([o["name"] for o in outfits]))
check("the body mesh is untouched by clothing generation",
      np.array_equal(V_after, body_before) and np.array_equal(T_after, T_body))
check("fabric defaults + authored overrides",
      outfits[0]["fabric"]["stretch"] == 28 and outfits[0]["fabric"]["wind"] == 1.0
      and outfits[1]["fabric"]["bend"] == wcloth.DEFAULT_FABRIC["bend"])

names = [p["name"] for p in outfits[0]["pieces"]]
check("mirrored pieces land on both sides",
      names == ["tunic", "sleeve.l", "sleeve.r", "trouser.l", "trouser.r"], repr(names))

for outfit in outfits:
    for piece in outfit["pieces"]:
        n_v = piece["rows"] * piece["cols"]
        check("%s/%s is a %dx%d quad grid" % (outfit["name"], piece["name"],
                                              piece["rows"], piece["cols"]),
              len(piece["verts"]) == n_v
              and len(piece["tris"]) == 2 * (piece["rows"] - 1) * piece["cols"])
        check("%s/%s pins match the mask" % (outfit["name"], piece["name"]),
              int(piece["pinMask"].sum()) == len(piece["pins"])
              and all(piece["pinMask"][p["vertex"]] for p in piece["pins"]))
        check("%s/%s pins are body bones" % (outfit["name"], piece["name"]),
              all(p["bone"] in bones for p in piece["pins"]),
              repr(sorted({p["bone"] for p in piece["pins"]})))
        f = piece["fit"]
        check("%s/%s sits clear of the body" % (outfit["name"], piece["name"]),
              f["minGap"] > 0.0 and f["minGap"] < f["meanGap"] + 1e-9,
              "min %.4f mean %.4f" % (f["minGap"], f["meanGap"]))
        check("%s/%s is fitted, not floating" % (outfit["name"], piece["name"]),
              f["meanGap"] <= f["clearance"] * 4.0
              and f["maxGap"] <= f["clearance"] * 8.0,
              "mean %.4f max %.4f clearance %.4f"
              % (f["meanGap"], f["maxGap"], f["clearance"]))

# mirrored sleeves are on opposite sides of the midline
sl = next(p for p in outfits[0]["pieces"] if p["name"] == "sleeve.l")
sr = next(p for p in outfits[0]["pieces"] if p["name"] == "sleeve.r")
check("left sleeve is on +X, right sleeve on -X",
      sl["verts"][:, 0].mean() > 0.05 and sr["verts"][:, 0].mean() < -0.05,
      "l %.3f r %.3f" % (sl["verts"][:, 0].mean(), sr["verts"][:, 0].mean()))

# manifest: Unity space, mirrored X, reversed winding, metres, pins intact
with tempfile.TemporaryDirectory() as td:
    jpath = os.path.join(td, "probe_outfit_working.json")
    gpath = os.path.join(td, "probe_outfit_working.gltf")
    wcloth.export_outfit_manifest(jpath, outfits[0], model, model.unity)
    wcloth.export_outfit_gltf(gpath, outfits[0], model)
    man = json.load(open(jpath))
    gltf = json.load(open(gpath))

check("manifest is in Unity space and metres",
      man["space"] == "unity" and man["units"] == "metres"
      and abs(man["heightMeters"] - 1.8) < 1e-9)
check("manifest pins name bones and positions",
      len(man["pins"]) == sum(len(p["pins"]) for p in outfits[0]["pieces"])
      and all("bone" in p and len(p["position"]) == 3 for p in man["pins"]))
tunic = next(p for p in outfits[0]["pieces"] if p["name"] == "tunic")
man_V = np.array(man["vertices"])
mpiece = next(p for p in man["pieces"] if p["name"] == "tunic")
sub = man_V[mpiece["vertexStart"]:mpiece["vertexEnd"]]
check("Unity X is mirrored relative to WAM X",
      abs(sub[:, 0].min() + tunic["verts"][:, 0].max() * 1.8) < 1e-3
      and abs(sub[:, 0].max() + tunic["verts"][:, 0].min() * 1.8) < 1e-3,
      "unity min x %.4f wam max x %.4f" % (sub[:, 0].min(),
                                            tunic["verts"][:, 0].max() * 1.8))
check("gltf has the pin mask in COLOR_0 and no skin",
      "COLOR_0" in gltf["meshes"][0]["primitives"][0]["attributes"]
      and "skins" not in gltf)

print("\n%d checks, %d failed" % (TOTAL, len(fails)))
if fails:
    for f in fails:
        print("  FAILED:", f)
    sys.exit(1)
print("All cloth checks passed.")
