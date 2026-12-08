# Bend Along Path

An Inkscape extension that bends an object or group so its length runs along a path.

![Bend Along Path demo](docs/demo.gif)

## Using it

1. Click the object or group you want to bend.
2. Shift+click the path to bend it along.
3. Pick **Extensions > Map's Edge Tools > General > Paths > Bend Along Path**.

There is no dialog. The result is one undo step.

## How it bends

- The object's long side (the longer side of its bounding box) runs along the path. The end nearer the path's start goes there.
- The object's center line follows the path, and its width across the path does not change.
- On each bend, the outside edge keeps its length and the inside edge is squeezed shorter, the way a strip of paper bends.
- If the object is longer than the path, the part past the end continues straight.
- Rectangles, circles, ellipses, lines, polylines and polygons are turned into paths first, keeping their colors and other attributes. Transforms inside the group are flattened.
- Curves are split every 0.5 mm so they bend smoothly. Short straight pieces that cross the object, such as the rungs of an Ink/Stitch satin column, stay straight.
- If the path is inside the selected group, it is left as it is.

## Install

1. Copy this folder into Inkscape's user extensions folder. To find it, open **Edit > Preferences > System** and look at **User extensions**.
2. Restart Inkscape.

## Requirements

Inkscape 1.x. Built and tested on Inkscape 1.4 on Linux.
