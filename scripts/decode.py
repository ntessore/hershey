"""Decode Hershey fonts in Hunt encoding.

This script can be called on the distributed *hersh.ocN* files::

    cat hersh.oc? | python decode.py > hersh.yml

"""

import sys
import pprint

# encoded value of zero
origin = ord("R")

# decode all lines
for line in sys.stdin:

    line = line.rstrip("\n")

    if not line:
        continue

    char = int(line[0:5])
    length = int(line[5:8])
    data = line[8:]
    while len(data) < 2 * length:
        assert len(line) == 72
        line = sys.stdin.readline().rstrip("\n")
        data += line
    assert len(data) == 2 * length

    bounds = [
        ord(data[0]) - origin,
        ord(data[1]) - origin,
    ]

    stroke = []
    strokes = [stroke]
    for i in range(1, length):
        x = ord(data[2 * i + 0]) - origin
        y = ord(data[2 * i + 1]) - origin
        if (x, y) == (-50, 0):
            stroke = []
            strokes.append(stroke)
        else:
            stroke.append([x, y])
    if not stroke:
        strokes.pop()

    print(f"{char:04d}:")
    print(f"- {bounds}")
    for stroke in strokes:
        s = pprint.pformat(stroke, width=70, compact=True)
        for line in s.splitlines():
            if line.startswith("["):
                print(f"- {line}")
            else:
                print(f"  {line}")
