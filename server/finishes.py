"""Stable per-building vertex colors. All material channels use byte RGBA."""
from functools import lru_cache
import random
def tile(uv,side):
    return int(uv[0]*side)+side*int((1-uv[1])*side)

# Each palette multiplies an existing textured surface. Keep the original as an option.
SIDING=('ffffff','bad3ef','ebba98','c2dec2','a7c1b2','ffe2ab','ae9790','9caecc','d9aeae','bed1cc','998c80','be986e')
ROOF=('ffffff','aab6c0','918783','c5cfc2','a9b6ad','987f74','797e88')
FACADE=('ffffff','e7d2b0','cad9ec','f2bfa6','c1d8c5','c6b7ad','dfdcce','b8c3cd','f3d7c8','aabbb3','edce99','d6c5cf')
TRIM=('ffffff','c4d8dc','f3deb5','c7d6bb','ded8d0','b2babd')
ACCENT=('ffffff','d8b6a4','aac6dd','93ad9e','b7927f','f2d49c','b9a1ab','909aa6')
@lru_cache(1024)
def colors(seed):
    r=random.Random(int(seed)^904393)
    return tuple(tuple(bytes.fromhex(r.choice(p)))+(255,) for p in (SIDING,ROOF,FACADE,TRIM,ACCENT))
