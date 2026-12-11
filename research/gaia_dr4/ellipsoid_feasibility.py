import numpy as np
from astropy.coordinates import SkyCoord
import astropy.units as u
from scipy.optimize import brentq
LY_PER_PC=3.26156
wow={'pos(+)':SkyCoord('19h25m02s','-26d57m'),'neg(-)':SkyCoord('19h27m55s','-26d57m')}
# name, RA, Dec, year seen at Earth, distance kpc (range)
sne=[('SN1006','15h02m48s','-41d57m',1006,(1.8,2.2)),
     ('Crab SN1054','05h34m32s','+22d00m',1054,(1.9,2.2)),
     ('SN1181/Pa30','00h53m11s','+67d30m',1181,(2.2,2.5)),
     ('Tycho SN1572','00h25m19s','+64d08m',1572,(2.5,4.0)),
     ('Kepler SN1604','17h30m42s','-21d29m',1604.8,(4.4,6.4)),
     ('Cas A ~1680','23h23m24s','+58d48m',1680,(3.3,3.7))]
t_wow=1977.62
for n,ra,de,ty,(D1,D2) in sne:
    c=SkyCoord(ra,de)
    for k,w in wow.items():
        th=c.separation(w).rad
        out=[]
        for D in (D1,D2):
            Dly=D*1000*LY_PER_PC
            dt=t_wow-ty
            f=lambda d: d+np.sqrt(Dly**2+d**2-2*Dly*d*np.cos(th))-Dly-dt
            try: d=brentq(f,1e-3,Dly*3); out.append(d/LY_PER_PC)
            except ValueError: out.append(np.nan)
        print(f"{n:14s} {k:7s} sep={np.degrees(th):6.1f}deg  delay={t_wow-ty:6.0f}yr  star distance on ellipsoid in 1977: {out[0]:7.1f}-{out[1]:7.1f} pc")
