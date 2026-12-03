import sys

from PIL import Image, ImageChops


def make_diff(original, reproduction, output):
    with Image.open(original) as image:
        scan = image.convert("L")
    with Image.open(reproduction) as image:
        specimen = image.convert("L")

    black, white = 0.08 * 255, 0.94 * 255
    levels = [
        round(255 * min(1, max(0, (value - black) / (white - black))))
        for value in range(256)
    ]
    scan = scan.point(levels)

    # Align the upper-left corners and pad the shorter image with white.
    size = scan.width, max(scan.height, specimen.height)
    scan_layer = Image.new("L", size, 255)
    specimen_layer = Image.new("L", size, 255)
    scan_layer.paste(scan)
    specimen_layer.paste(specimen)

    # Scan ink removes blue, specimen ink removes red, and either removes green.
    green = ImageChops.darker(specimen_layer, scan_layer)
    Image.merge("RGB", (specimen_layer, green, scan_layer)).save(output, dpi=(288, 288))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Usage: python3 diff.py ORIGINAL REPRODUCTION OUTPUT")
    make_diff(*sys.argv[1:])
