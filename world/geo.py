"""Projection and map geometry for the world reactor map."""
from pyproj import Transformer
W = 2160                      # render width (2x of 1080)
PROJ = "+proj=eqearth +lon_0=11.5 +datum=WGS84 +units=m"
_f = Transformer.from_crs(4326, PROJ, always_xy=True)
_xe = _f.transform(191.4, 0)[0]
X0, X1 = -_xe, _xe            # full world width
Y1 = _f.transform(11.5, 79.0)[1]
Y0 = _f.transform(11.5, -57.0)[1]
MAP_H = int(round((Y1 - Y0) / (X1 - X0) * W / 2) * 2)
