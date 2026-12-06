
## Notes copied from Claude memory (2026-12-06)

## project_inkscape_bend_along_path

Built 2026-11-05 for `/media/william/8TB-DRIVE/Projects/embroidery/military/test braid.svg` (group g171 along path810; path810 sitting inside g171 is a coincidence per the user).

Folder `bend-along-path/` (id `maps_edge.bend_along_path`, menu Map's Edge Tools > General > Paths, no dialog), symlinked into `~/.config/inkscape/extensions`. Tool Panel button General > Paths "Bend Along Path" (key `bend_path`, run/bend_path.inx). Registry backup: `~/.claude/backups/bend-along-path-20261105/`.

Behavior: select object/group first, then the path. Long axis = longer bbox side; the end nearer the path start goes there; centre line follows the path. Distance along is measured on the outside edge (centre arc length times 1 + |curvature| x half width), so the outside edge of every bend keeps its length and the inside compresses; width unchanged. Past the path end it continues straight. Transforms inside the group are flattened; segments split every 0.5 mm along the length, short cross segments (satin rungs) stay straight. sodipodi:nodetypes removed. A path inside the group is left alone.

Tested on a copy: test shape outer edge 60.0 stays 60.0, inner 52.2, width 10.0; braid 128 satins keep 5 subpaths each; Ink/Stitch CSV stitches both (2519 to 2421 stitches, no errors); panel dispatcher output identical. Both Inkscapes list it. Not yet run in the user's open Inkscape (needs restart). Not in git.

Related: [[project-maps-edge-tools-panel]].
