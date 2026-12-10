"""The omniscope pinhole camera: exact projection, boxes, visibility, and the construction of the plate.

Coordinates: mm, z up, the pinhole O at the origin. The camera looks straight up; the film is a cylinder of
radius r around the z axis below the pinhole, recording the band from d0 to d1 below it, over an arc of `arc`
degrees starting at world azimuth `cut` (the film runs with increasing azimuth).

A point P at azimuth phi, horizontal distance rho and height H above the pinhole sends its ray through O to the
film at azimuth phi + 180 deg and depth d = r*H/rho. On the developed film it sits at arc length s (from the cut)
and depth d.
"""
import math
from dataclasses import dataclass

TAU = 2 * math.pi


@dataclass
class Camera:
    r: float = 28.0      # film radius
    d0: float = 9.5      # band starts this far below the pinhole
    d1: float = 67.0     # ... and ends here
    arc: float = 310.0   # film arc, degrees
    cut: float = 0.0     # world azimuth (degrees) where the film starts

    @property
    def length(self):
        return self.r * math.radians(self.arc)


def project(cam, P):
    """(s, d): arc length along the film from the cut, and depth below the pinhole, of the image of P."""
    x, y, z = P; rho = math.hypot(x, y)
    film_az = math.atan2(y, x) + math.pi
    s = cam.r * ((film_az - math.radians(cam.cut)) % TAU)
    d = cam.r * z / rho if rho > 0 else math.inf
    return s, d


def recorded(cam, s, d):
    return cam.d0 <= d <= cam.d1 and 0 <= s <= cam.length
