"""What lies beyond the table, as an equirectangular strip covering 160 degrees
across and -55..+20 degrees of elevation."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

theme = load_theme()
if not theme.sky():  # a flat drawing in degrees brings its own camera
    c = camera((0, 0, 0), (0, 10, 0)).data
    c.type, c.panorama_type, c.clip_end = 'PANO', 'EQUIRECTANGULAR', 20000
    c.latitude_min, c.latitude_max = math.radians(-55), math.radians(20)
    c.longitude_min, c.longitude_max = math.radians(-80), math.radians(80)
    if hasattr(theme, 'FOCUS'):
        c.dof.use_dof = True
        c.dof.focus_distance, c.dof.aperture_fstop = theme.FOCUS
w = 1600 if FAST else 4096
render(os.path.join(CACHE, 'sky.png'), w, round(w * 75 / 160))
if hasattr(theme, 'extras'):
    theme.extras()
