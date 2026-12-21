p = 'cast/build_cast.py'
s = open(p, encoding='utf-8').read()
pairs = [
    # Mirelle: one-piece witch hat (cone + flared brim), rooted inside the head
    ("""  loft hat_brim bone=head at=0.80 dir=up len=0.025 material=hat
    ring 0.00 w=0.48 d=0.48
    ring 1.00 w=0.44 d=0.44
    cap start=none end=none
  loft hat_crown bone=head at=0.78 dir=up len=0.30 material=hat
    ring 0.00 w=0.36 d=0.36
    ring 0.25 w=0.27 d=0.27
    ring 0.70 w=0.16 d=0.16 fwd=0.02
    ring 1.00 w=0.03 d=0.03 fwd=0.06
    cap start=none end=point
""", """  loft hat bone=head at=0.50 dir=up len=0.44 material=hat
    ring 0.00 w=0.20 d=0.20
    ring 0.28 w=0.30 d=0.30
    ring 0.42 w=0.50 d=0.50
    ring 0.50 w=0.48 d=0.48
    ring 0.62 w=0.26 d=0.26
    ring 0.84 w=0.16 d=0.16 fwd=0.02
    ring 1.00 w=0.03 d=0.03 fwd=0.06
    cap start=none end=point
"""),
    # Mirelle: no hair cap (the hat covers it)
    ('        id="CH-08", file="mirelle", name="mirelle", title="Mirelle Hexwhisper",',
     '        id="CH-08", file="mirelle", name="mirelle", title="Mirelle Hexwhisper",\n        no_hair_top=True,'),
    # Brakk + Ulfgar beards sit clear of the chest
    ("""  loft beard bone=head at=0.10 dir=down len=0.10 material=hair
    ring 0.00 w=0.21 d=0.12 fwd=0.095
    ring 0.55 w=0.165 d=0.095 fwd=0.105
    ring 1.00 w=0.055 d=0.05 fwd=0.095
    cap start=none end=point
""", """  loft beard bone=head at=0.10 dir=down len=0.09 material=hair
    ring 0.00 w=0.21 d=0.10 fwd=0.115
    ring 0.55 w=0.165 d=0.085 fwd=0.13
    ring 1.00 w=0.055 d=0.05 fwd=0.125
    cap start=none end=point
"""),
    ("""  loft beard bone=head at=0.10 dir=down len=0.12 material=hair
    ring 0.00 w=0.20 d=0.12 fwd=0.09
    ring 0.55 w=0.16 d=0.095 fwd=0.10
    ring 1.00 w=0.06 d=0.05 fwd=0.095
    cap start=none end=point
""", """  loft beard bone=head at=0.10 dir=down len=0.10 material=hair
    ring 0.00 w=0.20 d=0.10 fwd=0.115
    ring 0.55 w=0.16 d=0.085 fwd=0.13
    ring 1.00 w=0.06 d=0.05 fwd=0.125
    cap start=none end=point
"""),
    ("""    body = BODY_HEAD + c.get("extra_head", "")""",
     """    head = BODY_HEAD
    if c.get("no_hair_top"):
        head = head[:head.index("  loft hair_top")]
    body = head + c.get("extra_head", "")"""),
]
for a, b in pairs:
    if a not in s:
        print("MISS:", a.splitlines()[0][:70])
    s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
