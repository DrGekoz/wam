p = 'wam/cloth.py'
s = open(p, encoding='utf-8').read()
s = s.replace("""        cross = (dp * dq) < 0
        if not np.any(cross):
            continue
        t = dp[cross] / (dp[cross] - dq[cross])
        pts.append(p[cross] + (q[cross] - p[cross]) * t[:, None])""", """        # A vertex sitting exactly on the plane counts as crossing, so a
        # section taken at a ring height is not empty.
        cross = ((dp <= 0) & (dq > 0)) | ((dq <= 0) & (dp > 0))
        if not np.any(cross):
            continue
        t = dp[cross] / (dp[cross] - dq[cross])
        pts.append(p[cross] + (q[cross] - p[cross]) * t[:, None])""")
open(p, 'w', encoding='utf-8').write(s)

p = 'cast/build_cast.py'
s = open(p, encoding='utf-8').read()
pairs = [
    ("""    loft foot bones=foot..foot material=boot
      ring 0.00 w=0.10 d=0.125
      ring 0.55 w=0.105 d=0.105
      ring 1.00 w=0.085 d=0.065
      cap start=flat end=dome""", """    loft foot bones=foot..foot material=boot
      ring 0.00 w=0.10 d=0.125 up=-0.016
      ring 0.55 w=0.105 d=0.105 up=-0.016
      ring 1.00 w=0.085 d=0.065 up=-0.016
      cap start=flat end=dome"""),
    ('attach nose bone=head at=0.38 offset=(0,0.0,0.132) kind=box w=0.045 d=0.055 h=0.065 material=skin_d',
     'attach nose bone=head at=0.38 offset=(0,0.0,0.132) kind=box w=0.045 d=0.055 h=0.065 material=skin_d on=head inset=0.012'),
    ('attach brow_l bone=head at=0.60 offset=(0.066,0.040,0.118) kind=box w=0.08 d=0.045 h=0.032 material=hair',
     'attach brow_l bone=head at=0.60 offset=(0.066,0.040,0.118) kind=box w=0.08 d=0.045 h=0.032 material=hair on=head inset=0.016'),
    ('attach brow_r bone=head at=0.60 offset=(-0.066,0.040,0.118) kind=box w=0.08 d=0.045 h=0.032 material=hair',
     'attach brow_r bone=head at=0.60 offset=(-0.066,0.040,0.118) kind=box w=0.08 d=0.045 h=0.032 material=hair on=head inset=0.016'),
    ('attach eye_l bone=head at=0.47 offset=(0.064,0.0,0.122) kind=eye size=0.024 material=eye',
     'attach eye_l bone=head at=0.47 offset=(0.064,0.0,0.122) kind=eye size=0.024 material=eye on=head inset=0.008'),
    ('attach eye_r bone=head at=0.47 offset=(-0.064,0.0,0.122) kind=eye size=0.024 material=eye',
     'attach eye_r bone=head at=0.47 offset=(-0.064,0.0,0.122) kind=eye size=0.024 material=eye on=head inset=0.008'),
    ('loft ear bone=head at=0.52 offset=(0.115,0,0) dir=side len=0.13 material=skin',
     'loft ear bone=head at=0.52 offset=(0.115,0,0) dir=side len=0.13 material=skin on=head inset=0.02'),
    ('loft ear bone=head at=0.50 offset=(0.115,0,0) dir=side len=0.07 material=skin',
     'loft ear bone=head at=0.50 offset=(0.115,0,0) dir=side len=0.07 material=skin on=head inset=0.015'),
    ('sweep tusk bone=head at=0.22 offset=(0.062,0,0.105) dir=up tilt=-8 len=0.06 material=bone',
     'sweep tusk bone=head at=0.22 offset=(0.062,0,0.105) dir=up tilt=-8 len=0.06 material=bone on=head inset=0.012 press=off'),
    ('sweep horn bone=head at=0.78 offset=(0.085,0.01,0.0) dir=up tilt=26 len=0.10 material=horn',
     'sweep horn bone=head at=0.78 offset=(0.085,0.01,0.0) dir=up tilt=26 len=0.10 material=horn on=head inset=0.02 press=off'),
    ("""    loft braid bone=head at=0.42 offset=(0.115,-0.02,0.02) dir=down len=0.18 material=hair
      ring 0.00 w=0.055 d=0.06
      ring 0.55 w=0.06 d=0.065
      ring 1.00 w=0.03 d=0.03
      cap start=none end=point""", """    loft braid bone=head at=0.40 offset=(0.105,-0.02,-0.02) dir=down len=0.11 material=hair on=head inset=0.02
      ring 0.00 w=0.05 d=0.055
      ring 0.55 w=0.055 d=0.06
      ring 1.00 w=0.03 d=0.03
      cap start=none end=point"""),
    ("""  loft hat_brim bone=head at=0.86 dir=up len=0.03 material=hat
    ring 0.00 w=0.46 d=0.46
    ring 1.00 w=0.40 d=0.40
    cap start=none end=none
  loft hat_crown bone=head at=0.88 dir=up len=0.26 material=hat
    ring 0.00 w=0.34 d=0.34
    ring 0.25 w=0.26 d=0.26
    ring 0.70 w=0.16 d=0.16 fwd=0.02
    ring 1.00 w=0.03 d=0.03 fwd=0.06
    cap start=none end=point""", """  loft hat_brim bone=head at=0.80 dir=up len=0.025 material=hat
    ring 0.00 w=0.48 d=0.48
    ring 1.00 w=0.44 d=0.44
    cap start=none end=none
  loft hat_crown bone=head at=0.78 dir=up len=0.30 material=hat
    ring 0.00 w=0.36 d=0.36
    ring 0.25 w=0.27 d=0.27
    ring 0.70 w=0.16 d=0.16 fwd=0.02
    ring 1.00 w=0.03 d=0.03 fwd=0.06
    cap start=none end=point"""),
]
for a, b in pairs:
    if a not in s:
        print("MISS:", a.splitlines()[0][:70])
    s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
