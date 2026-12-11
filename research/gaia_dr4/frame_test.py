"""Hydrogen-line Schelling-frame test for the Wow! signal.
If a transmitter emitted at the HI rest frequency in reference frame F, the signal
would arrive with heliocentric radial velocity v_pred(F) = -(v_sun_in_F . n).
Compare with the observed heliocentric velocity (Mendez et al. 2025 Table 4: -84 +/- 1 km/s).
"""
import numpy as np, astropy.units as u
from astropy.coordinates import SkyCoord, EarthLocation, Galactocentric, ICRS, LSR, CartesianDifferential
from astropy.time import Time
V_OBS, V_OBS_ERR = -84.0, 1.0          # heliocentric, km/s (frozen vector)
CHAN = 2.11                            # 10 kHz channel width in km/s
fields = {'positive horn': SkyCoord('19h25m02s', '-26d57m'), 'negative horn': SkyCoord('19h27m55s', '-26d57m')}
t = Time('1977-08-16T03:16:06', scale='utc')
bigear = EarthLocation(lat=40.0703*u.deg, lon=-83.0397*u.deg, height=280*u.m)  # Big Ear, Delaware OH (approx.)
def sun_vel_proj(frame_name, n):
    """km/s component of the Sun's velocity (relative to frame) along unit vector n (ICRS)."""
    if frame_name == 'LSR (Schoenrich+2010)':
        v = np.array([11.1, 12.24, 7.25])  # U,V,W Galactic
    elif frame_name == 'Galactic rest (astropy v4.0: R0=8.122 kpc)':
        g = Galactocentric(); v = g.galcen_v_sun.d_xyz.to(u.km/u.s).value  # galactocentric Cartesian ~ U,V,W
    elif frame_name == 'CMB (Planck 2018 dipole)':
        d = SkyCoord(l=264.021*u.deg, b=48.253*u.deg, frame='galactic')
        dv = 369.82*np.array(d.cartesian.xyz)
        return float(np.dot(dv, n))
    gal_n = n
    return float(np.dot(v, gal_n))
for name, c in fields.items():
    g = c.galactic; n = np.array(g.cartesian.xyz)
    print(f"\n{name}: l={g.l.deg:.3f} b={g.b.deg:.3f}")
    # Earth-targeted: emitter pre-corrects so the line arrives at rest in the observer's (topocentric) frame
    vbary_corr = c.radial_velocity_correction(kind='barycentric', obstime=t, location=bigear).to(u.km/u.s).value
    rows = [('Earth-targeted (topocentric rest)', -vbary_corr)]
    for F in ['LSR (Schoenrich+2010)', 'Galactic rest (astropy v4.0: R0=8.122 kpc)', 'CMB (Planck 2018 dipole)']:
        rows.append((F, -sun_vel_proj(F, n)))
    for F, vp in rows:
        diff = V_OBS - vp
        print(f"  {F:45s} predicted v_helio = {vp:+8.1f} km/s   obs-pred = {diff:+7.1f} km/s  ({abs(diff)/np.hypot(V_OBS_ERR, CHAN/2):5.1f} x tolerance)")
    print(f"  Sender's own rest frame: host star must have heliocentric RV = {V_OBS:+.0f} +/- {np.hypot(V_OBS_ERR, CHAN/2):.1f} km/s (+/- orbital speed if uncorrected)")
