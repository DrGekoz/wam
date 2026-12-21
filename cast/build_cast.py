"""Generate the eight WAM cast members (3 clothing sets each).

Every character shares one skeleton (same bone names, lengths, directions) so
the shared animation set applies to all of them, and shares the same body part
topology; they differ by height, girth, palette, signature geometry and their
three authored outfits. Outfits are generated as separate fitted cloth meshes
by wam.cloth — never merged into the body.

Run:  ./.venv/Scripts/python.exe cast/build_cast.py
"""
from __future__ import annotations

import os

ROOT = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# shared skeleton + body
# ---------------------------------------------------------------------------

SKELETON = """skeleton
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
"""

BODY_HEAD = """parts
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

  attach nose bone=head at=0.38 offset=(0,0.0,0.132) kind=box w=0.045 d=0.055 h=0.065 material=skin_d on=head inset=0.012
  attach brow_l bone=head at=0.60 offset=(0.066,0.040,0.118) kind=box w=0.08 d=0.045 h=0.032 material=hair on=head inset=0.016
  attach brow_r bone=head at=0.60 offset=(-0.066,0.040,0.118) kind=box w=0.08 d=0.045 h=0.032 material=hair on=head inset=0.016
  attach eye_l bone=head at=0.47 offset=(0.064,0.0,0.122) kind=eye size=0.024 material=eye on=head inset=0.008
  attach eye_r bone=head at=0.47 offset=(-0.064,0.0,0.122) kind=eye size=0.024 material=eye on=head inset=0.008

  loft hair_top bone=head at=0.80 dir=up len=0.085 material=hair
    ring 0.00 w=0.22 d=0.22 fwd=-0.02
    ring 1.00 w=0.11 d=0.11 fwd=-0.02
    cap start=none end=dome
"""

BODY_MIRROR = """  mirror
    loft arm bones=upper_arm..forearm material=skin
      ring 0.00 w=0.115 d=0.115
      ring 0.30 w=0.10 d=0.10
      ring 0.75 w=0.082 d=0.082
      ring 1.00 w=0.066 d=0.066
      cap start=dome end=none

    loft hand bones=hand..hand material=skin continues=arm
      ring 0.00 w=0.066 d=0.066
      ring 0.55 w=0.088 d=0.062
      ring 1.00 w=0.06 d=0.042
      cap end=dome

    loft leg bones=thigh..shin material=skin
      ring 0.00 w=0.135 d=0.14
      ring 0.35 w=0.12 d=0.126
      ring 0.66 w=0.098 d=0.103 material=boot
      ring 1.00 w=0.094 d=0.10 material=boot
      cap start=dome end=flat

    loft foot bones=foot..foot material=boot
      ring 0.00 w=0.10 d=0.125 up=-0.016
      ring 0.55 w=0.105 d=0.105 up=-0.016
      ring 1.00 w=0.085 d=0.065 up=-0.016
      cap start=flat end=dome
"""

BASE_PALETTE = [
    ("skin", "#b9795a"), ("skin_d", "#8f5a42"), ("hair", "#c4552f"),
    ("eye", "#1d1a16"), ("boot", "#2c2119"), ("bone", "#e6dcc0"),
    ("horn", "#3a2c2a"), ("metal", "#8d939c"), ("trim", "#c9a24a"),
    ("cloth", "#7a2f2c"), ("cloth2", "#3b4a63"), ("cloak", "#4c5a3a"),
    ("silk", "#6b3f6e"), ("linen", "#cfc3a4"), ("fur", "#8a6a44"),
    ("leather", "#4a3222"), ("hat", "#2b1b3a"), ("under", "#d8cdb8"),
]


def outfit(name, fabric, pieces):
    lines = ["  outfit %s" % name, "    fabric %s" % fabric]
    lines += ["    " + p for p in pieces]
    lines.append("  end")
    return "\n".join(lines)


def sleeve(mat, t1="0.95", clearance="0.012"):
    return ("piece sleeve cover=arm bones=upper_arm..forearm t0=0.0 t1=%s "
            "rows=10 cols=12 clearance=%s material=%s pins=top:2 mirror"
            % (t1, clearance, mat))


def trouser(mat, clearance="0.012"):
    return ("piece trouser cover=leg bones=thigh..shin t0=0.05 t1=0.92 "
            "rows=12 cols=14 clearance=%s material=%s pins=top:2 mirror"
            % (clearance, mat))


def tunic(mat, top="0.695", bottom="0.48", rows="14", cols="28",
          clearance="0.014"):
    return ("piece tunic cover=torso top=%s bottom=%s rows=%s cols=%s "
            "clearance=%s material=%s pins=top:2"
            % (top, bottom, rows, cols, clearance, mat))


def skirt(mat, top="0.50", bottom="0.24", rows="12", cols="32",
          clearance="0.020"):
    return ("piece skirt cover=torso+leg top=%s bottom=%s rows=%s cols=%s "
            "clearance=%s material=%s pins=top:2"
            % (top, bottom, rows, cols, clearance, mat))


def coat(mat, top="0.695", bottom="0.30", rows="18", cols="32",
         clearance="0.020"):
    return ("piece coat cover=torso+leg top=%s bottom=%s rows=%s cols=%s "
            "clearance=%s material=%s pins=top:2"
            % (top, bottom, rows, cols, clearance, mat))


# ---------------------------------------------------------------------------
# the cast
# ---------------------------------------------------------------------------

CAST = [
    dict(
        id="CH-01", file="brakk", name="brakk", title="Brakk the Brawler",
        height=1.55, girth=1.02,
        palette=[("skin", "#b9795a"), ("skin_d", "#8f5a42"), ("hair", "#c4552f"),
                 ("cloth", "#7a2f2c"), ("cloak", "#4c5a3a"), ("silk", "#6b3f6e"),
                 ("cloth2", "#3b4a63"), ("fur", "#8a6a44")],
        extra_head="""  loft beard bone=head at=0.10 dir=down len=0.09 material=hair
    ring 0.00 w=0.21 d=0.10 fwd=0.115
    ring 0.55 w=0.165 d=0.085 fwd=0.13
    ring 1.00 w=0.055 d=0.05 fwd=0.125
    cap start=none end=point
""",
        extra_mirror="",
        outfits=[
            outfit("tavern", "stretch=30 shear=30 bend=1.2 wind=1.0",
                   [tunic("cloth"), sleeve("cloth")]),
            outfit("field", "stretch=24 shear=24 bend=1.6 wind=1.15",
                   [coat("cloak"), sleeve("cloak", "0.98", "0.016"),
                    trouser("cloth2")]),
            outfit("noble", "stretch=34 shear=34 bend=1.0 wind=0.85",
                   [tunic("silk", "0.695", "0.48", "14", "28", "0.013"),
                    sleeve("silk", "0.90", "0.011"), skirt("silk", "0.50", "0.20")]),
        ],
    ),
    dict(
        id="CH-02", file="lyra", name="lyra", title="Lyra the Ranger",
        height=1.72, girth=0.92,
        palette=[("skin", "#e0a982"), ("skin_d", "#b8845f"), ("hair", "#6b4226"),
                 ("eye", "#2f5a35"), ("cloth", "#3f6b4a"), ("cloak", "#6a5638"),
                 ("silk", "#7a3b55"), ("cloth2", "#4a4a5a"), ("fur", "#9a7b52")],
        extra_head="""  loft ponytail bone=head at=0.78 dir=back len=0.20 material=hair
    ring 0.00 w=0.10 d=0.09
    ring 0.45 w=0.085 d=0.08
    ring 1.00 w=0.03 d=0.03
    cap start=none end=point
""",
        extra_mirror="",
        outfits=[
            outfit("tavern", "stretch=32 shear=32 bend=1.1 wind=1.0",
                   [tunic("cloth"), sleeve("cloth"),
                    skirt("linen", "0.50", "0.28")]),
            outfit("field", "stretch=26 shear=26 bend=1.5 wind=1.15",
                   [coat("cloak"), sleeve("cloak", "0.98", "0.016"),
                    trouser("cloth2")]),
            outfit("noble", "stretch=36 shear=36 bend=0.9 wind=0.8",
                   [tunic("silk", "0.695", "0.48", "14", "28", "0.013"),
                    sleeve("silk", "0.90", "0.011"), skirt("silk", "0.50", "0.18")]),
        ],
    ),
    dict(
        id="CH-03", file="elowen", name="elowen", title="Elowen the Arcanist",
        height=1.86, girth=0.86,
        palette=[("skin", "#f0d3c0"), ("skin_d", "#c9a891"), ("hair", "#e8e2c8"),
                 ("eye", "#3f7f9a"), ("cloth", "#2f4f7a"), ("cloak", "#3a5f6a"),
                 ("silk", "#4a3a7a"), ("cloth2", "#2a3550"), ("linen", "#d8d2c0")],
        extra_head="",
        extra_mirror="""    loft ear bone=head at=0.52 offset=(0.115,0,0) dir=side len=0.13 material=skin on=head inset=0.02
      ring 0.00 w=0.06 d=0.075
      ring 0.55 w=0.045 d=0.05
      ring 1.00 w=0.012 d=0.012
      cap start=none end=point
""",
        outfits=[
            outfit("tavern", "stretch=30 shear=30 bend=1.3 wind=1.1",
                   [tunic("cloth"), sleeve("cloth"),
                    skirt("cloth", "0.50", "0.16")]),
            outfit("field", "stretch=26 shear=26 bend=1.5 wind=1.2",
                   [coat("cloak"), sleeve("cloak", "0.98", "0.016"),
                    trouser("cloth2")]),
            outfit("noble", "stretch=38 shear=38 bend=0.8 wind=0.75",
                   [tunic("silk", "0.695", "0.48", "14", "28", "0.013"),
                    sleeve("silk", "0.92", "0.011"), skirt("silk", "0.50", "0.14")]),
        ],
    ),
    dict(
        id="CH-04", file="gromm", name="gromm", title="Gromm Ironjaw",
        height=1.98, girth=1.14,
        palette=[("skin", "#6f8f4e"), ("skin_d", "#4f6a38"), ("hair", "#1e1a16"),
                 ("eye", "#c9a13a"), ("cloth", "#5a3a2a"), ("cloak", "#3a2f2a"),
                 ("silk", "#7a2a2a"), ("cloth2", "#2f3a2f"), ("fur", "#6a5638")],
        extra_head="""  loft beard bone=head at=0.10 dir=down len=0.07 material=hair
    ring 0.00 w=0.17 d=0.09 fwd=0.12
    ring 0.60 w=0.12 d=0.075 fwd=0.135
    ring 1.00 w=0.04 d=0.035 fwd=0.13
    cap start=none end=point
""",
        extra_mirror="""    sweep tusk bone=head at=0.28 offset=(0.07,0,0.115) dir=up tilt=-10 len=0.065 material=bone on=head inset=0.008 press=off
      seg len=0.045 r=0.017 fwd=10
      seg len=0.03 r=0.008 fwd=14 tip
""",
        outfits=[
            outfit("tavern", "stretch=22 shear=22 bend=1.8 wind=1.05",
                   [tunic("leather", "0.695", "0.50", "12", "26", "0.016"),
                    sleeve("leather", "0.70", "0.014")]),
            outfit("field", "stretch=20 shear=20 bend=2.0 wind=1.2",
                   [coat("fur", "0.695", "0.34", "16", "30", "0.024"),
                    sleeve("fur", "0.98", "0.020"), trouser("cloth2")]),
            outfit("noble", "stretch=28 shear=28 bend=1.2 wind=0.9",
                   [tunic("silk", "0.695", "0.48", "14", "28", "0.014"),
                    sleeve("silk", "0.90", "0.012"), skirt("silk", "0.50", "0.20")]),
        ],
    ),
    dict(
        id="CH-05", file="tilly", name="tilly", title="Tilly Pemberton",
        height=1.18, girth=1.08,
        palette=[("skin", "#f2c9a5"), ("skin_d", "#d0a07a"), ("hair", "#d9a13b"),
                 ("eye", "#4a6f3a"), ("cloth", "#c96a4a"), ("cloak", "#7a8f4a"),
                 ("silk", "#c98fb0"), ("cloth2", "#5a6a8a"), ("linen", "#efe6cf")],
        extra_head="""  loft bun_l bone=head at=0.86 offset=(0.10,0,-0.02) dir=up len=0.09 material=hair
    ring 0.00 w=0.13 d=0.13
    ring 1.00 w=0.07 d=0.07
    cap start=none end=dome
  loft bun_r bone=head at=0.86 offset=(-0.10,0,-0.02) dir=up len=0.09 material=hair
    ring 0.00 w=0.13 d=0.13
    ring 1.00 w=0.07 d=0.07
    cap start=none end=dome
""",
        extra_mirror="""    loft ear bone=head at=0.50 offset=(0.115,0,0) dir=side len=0.07 material=skin on=head inset=0.015
      ring 0.00 w=0.055 d=0.07
      ring 1.00 w=0.03 d=0.04
      cap start=none end=dome
""",
        outfits=[
            outfit("tavern", "stretch=34 shear=34 bend=1.0 wind=1.0",
                   [tunic("cloth"), sleeve("cloth", "0.8", "0.012"),
                    skirt("linen", "0.50", "0.30", "10", "28")]),
            outfit("field", "stretch=28 shear=28 bend=1.4 wind=1.1",
                   [coat("cloak"), sleeve("cloak", "0.98", "0.016"),
                    trouser("cloth2")]),
            outfit("noble", "stretch=38 shear=38 bend=0.9 wind=0.8",
                   [tunic("silk", "0.695", "0.48", "14", "28", "0.013"),
                    sleeve("silk", "0.90", "0.011"), skirt("silk", "0.50", "0.22")]),
        ],
    ),
    dict(
        id="CH-06", file="sable", name="sable", title="Sable Nightwarden",
        height=1.70, girth=0.90,
        palette=[("skin", "#9b3b4f"), ("skin_d", "#6f2a3a"), ("hair", "#1d1620"),
                 ("eye", "#e0c040"), ("cloth", "#2a2530"), ("cloak", "#3a2a4a"),
                 ("silk", "#5a1f3a"), ("cloth2", "#22202a"), ("leather", "#3a2a2a")],
        extra_head="",
        extra_mirror="""    sweep horn bone=head at=0.78 offset=(0.085,0.01,0.0) dir=up tilt=26 len=0.10 material=horn on=head inset=0.02 press=off
      seg len=0.06 r=0.026 back=12
      seg len=0.055 r=0.017 back=18 curl=22
      seg len=0.04 r=0.007 back=16 curl=28 tip
""",
        outfits=[
            outfit("tavern", "stretch=28 shear=28 bend=1.4 wind=1.0",
                   [tunic("leather", "0.695", "0.50", "12", "26", "0.014"),
                    sleeve("leather", "0.80", "0.012")]),
            outfit("field", "stretch=24 shear=24 bend=1.6 wind=1.2",
                   [coat("cloak"), sleeve("cloak", "0.98", "0.016"),
                    trouser("cloth2")]),
            outfit("noble", "stretch=34 shear=34 bend=1.0 wind=0.85",
                   [tunic("silk", "0.695", "0.48", "14", "28", "0.013"),
                    sleeve("silk", "0.90", "0.011"), skirt("silk", "0.50", "0.18")]),
        ],
    ),
    dict(
        id="CH-07", file="ulfgar", name="ulfgar", title="Ulfgar Stormbraid",
        height=1.90, girth=1.08,
        palette=[("skin", "#d9a07c"), ("skin_d", "#b07a58"), ("hair", "#d8c070"),
                 ("eye", "#4a7a9a"), ("cloth", "#5a4a3a"), ("cloak", "#4a5a6a"),
                 ("silk", "#3a4a5a"), ("cloth2", "#3a3a44"), ("fur", "#a08050")],
        extra_head="""  loft beard bone=head at=0.10 dir=down len=0.10 material=hair
    ring 0.00 w=0.20 d=0.10 fwd=0.115
    ring 0.55 w=0.16 d=0.085 fwd=0.13
    ring 1.00 w=0.06 d=0.05 fwd=0.125
    cap start=none end=point
""",
        extra_mirror="""    loft braid bone=head at=0.40 offset=(0.105,-0.02,-0.02) dir=down len=0.11 material=hair on=head inset=0.02
      ring 0.00 w=0.05 d=0.055
      ring 0.55 w=0.055 d=0.06
      ring 1.00 w=0.03 d=0.03
      cap start=none end=point
""",
        outfits=[
            outfit("tavern", "stretch=26 shear=26 bend=1.5 wind=1.05",
                   [tunic("leather", "0.695", "0.50", "14", "28", "0.015"),
                    sleeve("leather", "0.85", "0.013")]),
            outfit("field", "stretch=22 shear=22 bend=1.8 wind=1.2",
                   [coat("cloak"), sleeve("cloak", "0.98", "0.016"),
                    trouser("cloth2")]),
            outfit("noble", "stretch=30 shear=30 bend=1.1 wind=0.9",
                   [tunic("silk", "0.695", "0.48", "14", "28", "0.013"),
                    sleeve("silk", "0.90", "0.011"), skirt("silk", "0.50", "0.18")]),
        ],
    ),
    dict(
        id="CH-08", file="mirelle", name="mirelle", title="Mirelle Hexwhisper",
        no_hair_top=True,
        height=1.66, girth=0.96,
        palette=[("skin", "#d8b8a0"), ("skin_d", "#b09078"), ("hair", "#2b1b3a"),
                 ("eye", "#7a4a9a"), ("cloth", "#3a2a4a"), ("cloak", "#2a2a3a"),
                 ("silk", "#4a2a5a"), ("cloth2", "#2a2434"), ("hat", "#2b1b3a")],
        extra_head="""  loft hat bone=head at=0.72 dir=up len=0.42 material=hat
    ring 0.00 w=0.20 d=0.20
    ring 0.22 w=0.30 d=0.30
    ring 0.36 w=0.50 d=0.50
    ring 0.44 w=0.48 d=0.48
    ring 0.58 w=0.26 d=0.26
    ring 0.82 w=0.16 d=0.16 fwd=0.02
    ring 1.00 w=0.03 d=0.03 fwd=0.06
    cap start=none end=point
""",
        extra_mirror="",
        outfits=[
            outfit("tavern", "stretch=32 shear=32 bend=1.1 wind=1.0",
                   [tunic("cloth"), sleeve("cloth"),
                    skirt("cloth", "0.50", "0.18")]),
            outfit("field", "stretch=24 shear=24 bend=1.6 wind=1.2",
                   [coat("cloak"), sleeve("cloak", "0.98", "0.016"),
                    trouser("cloth2")]),
            outfit("noble", "stretch=36 shear=36 bend=0.9 wind=0.8",
                   [tunic("silk", "0.695", "0.48", "14", "28", "0.013"),
                    sleeve("silk", "0.90", "0.011"), skirt("silk", "0.50", "0.14")]),
        ],
    ),
]


def render(c):
    pal = dict(BASE_PALETTE)
    pal.update(dict(c["palette"]))
    lines = ["model %s" % c["name"],
             "  height %.2f" % c["height"],
             "  girth %.2f" % c["girth"],
             "  style chunky", "", "palette"]
    for k, v in pal.items():
        lines.append("  %-7s %s" % (k, v))
    lines.append("")
    lines.append(SKELETON.rstrip())
    lines.append("")
    head = BODY_HEAD
    if c.get("no_hair_top"):
        head = head[:head.index("  loft hair_top")]
    body = head + c.get("extra_head", "")
    if c.get("extra_mirror"):
        body += "\n" + BODY_MIRROR + c["extra_mirror"] + "  end\nend\n"
    else:
        body += "\n" + BODY_MIRROR + "  end\nend\n"
    lines.append(body.rstrip())
    lines.append("")
    lines.append("clothing")
    for o in c["outfits"]:
        lines.append(o)
    lines.append("end")
    lines.append("")
    lines.append("unity")
    lines.append("  pins auto")
    lines.append("  substeps=1 iterations=4 gravity=9.81 damping=1.2 wind=1.0")
    lines.append("end")
    return "\n".join(lines) + "\n"


def main():
    for c in CAST:
        d = os.path.join(ROOT, c["id"])
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, c["file"] + ".wam")
        with open(path, "w", encoding="utf-8") as f:
            f.write(render(c))
        print("wrote", path)


if __name__ == "__main__":
    main()
