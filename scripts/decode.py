"""Decode Hershey fonts in Hunt encoding.

This script can be called on the distributed *hersh.ocN* files::

    cat hersh.oc? | python decode.py > hersh.yml

"""

import sys

# encoded value of zero
origin = ord("R")

# header
print("[characters]")

# decode all lines
for line in sys.stdin:

    line = line.rstrip("\n")

    if not line:
        continue

    char = str.strip(line[0:5])
    length = int(line[5:8])
    data = line[8:]
    while len(data) < 2 * length:
        assert len(line) == 72
        line = sys.stdin.readline().rstrip("\n")
        data += line
    assert len(data) == 2 * length

    bounds = (
        ord(data[0]) - origin,
        ord(data[1]) - origin,
    )

    stroke = []
    strokes = [stroke]
    for i in range(1, length):
        x = ord(data[2 * i + 0]) - origin
        y = ord(data[2 * i + 1]) - origin
        if (x, y) == (-50, 0):
            stroke = []
            strokes.append(stroke)
        else:
            stroke.append((x, y))
    if not stroke:
        strokes.pop()

    print("\n{} = {}".format(char, bounds))
    for stroke in strokes:
        print("  {}".format(", ".join(map(str, stroke))))
