"""Map-aligned development groups, independent of tile origins and feature order."""
from bisect import bisect_right
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class DistrictGrid:
    lat:float
    lon:float
    degrees:float
    east:tuple
    north:tuple

    def local(self,y,x):
        a=math.radians(self.degrees)
        dx=(x-self.lon)*111320*math.cos(math.radians(self.lat))
        dy=(y-self.lat)*111100
        return dx*math.cos(a)+dy*math.sin(a),dy*math.cos(a)-dx*math.sin(a)

    def block(self,y,x):
        u,v=self.local(y,x)
        return bisect_right(self.east,u),bisect_right(self.north,v)
