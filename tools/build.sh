#!/bin/sh
# Rebuilds everything the website uses from the source drawing and the asset definitions.
# Needs: python3 with shapely, numpy, scipy, opencv-python-headless, pillow; and rsvg-convert (librsvg).
#   pip install shapely numpy scipy opencv-python-headless pillow
set -e
cd "$(dirname "$0")"
python3 assets.py                       # asset pack -> map-assets/
python3 export_types.py                 # pin picker list -> ../assets/asset-types.json
cp map-assets/map-assets-sprite.svg ../assets/
python3 build.py                        # styled map -> edo-provinces-map.svg, map-nolabels.svg, labels.svg, districts.json
cp districts.json ../map/districts.json
cp edo-provinces-map.svg ../map/map-artwork.svg
cp labels.svg ../map/labels.svg
echo "Rendering 4x artwork (takes a few minutes)..."
rsvg-convert -z 4 map-nolabels.svg -o big.png   # tiles have no printed names; those are map/labels.svg
rm -rf ../map/tiles
python3 make_tiles.py big.png ../map/tiles
rm big.png
python3 make_wood.py ../css/wood.jpg      # wooden table texture
echo "Done."
