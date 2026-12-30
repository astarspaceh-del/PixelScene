# 示例美术临摹自《人格解体》，仅供研究，禁止商用。脚本商用范围见仓库根目录 LICENSE.md。
"""Harbour mail cart. Local origin is on the quay below the full silhouette."""

from math import cos, pi, sin


def _wheel(p, x):
    radius = 10
    p.beam("iron", (x, -13, radius), (x, 12, radius), 2)
    p.beam("trim", (x, 10, radius), (x, 13, radius), radius, sides=12)

    def rim(r, i, y=-14):
        angle = i * pi / 6
        return (x + r * cos(angle), y, radius + r * sin(angle))

    for i in range(12):
        p.prism("iron", [rim(10, i), rim(10, i + 1), rim(7.8, i + 1), rim(7.8, i)], (0, 3, 0))
    for i in (1, 3, 5):
        p.beam("oak", rim(8.7, i, -12.5), rim(8.7, i + 6, -12.5), 1, sides=6)
    p.beam("wood", (x, -11, 10), (x, -15, 10), 3)
    p.beam("gold", (x, -15, 10), (x, -16, 10), 1.7)


def add_cart(p):
    for x in (-30, 10):
        _wheel(p, x)

    p.box("trim", (-41, -10, 11), (21, 10, 14))
    for y in (-10, 9):
        p.box("red", (-40, y, 14), (20, y + 1, 24))
        p.box("oak", (-41, y - 0.5, 23), (21, y + 1.5, 25))
    for x in (-41, 18):
        p.box("wood", (x, -10, 14), (x + 3, 10, 24))
        p.box("trim", (x, -11, 12), (x + 3, -9, 25))
        p.box("gold", (x, -11.5, 22), (x + 3, -10, 25))
    for y in (-8, 8):
        p.beam("wood", (18, y, 13), (39, y, 27), 2, sides=6)
        p.beam("gold", (34, y, 23.7), (36, y, 25), 2.3)
    p.beam("trim", (39, -10, 27), (39, 10, 27), 2.2)

    # A raised envelope on the side panel, clear of the wheels.
    p.box("wine", (-19, -11, 14), (-1, -10, 23))
    p.box("cream", (-17, -12, 15), (-3, -11, 22))
    for x in (-17, -3):
        p.beam("wine", (x, -12.3, 22), (-10, -12.3, 17), 0.85)

    def parcel(mat, cord, x, w, d, z, top):
        mid = x + w / 2
        p.box(mat, (x, -d, z), (x + w, d, top))
        p.box(cord, (mid - 1, -d - 0.4, z), (mid + 1, d, top + 0.4))
        p.box(cord, (x - 0.3, -1, z), (x + w + 0.3, 1, top + 0.5))
        p.box("paper", (x + 1, -d - 0.5, top - 6), (x + 6, -d, top - 2))

    parcel("oak", "trim", -37, 21, 8, 14, 30)
    parcel("red", "rope", -35, 17, 7, 30, 42)
    parcel("teal", "rope", -15, 15, 8, 14, 36)
    p.oval("rope", (-26.5, 0, 43), (2.6, 2, 1.5))

    # Tied leather sack sits against the lower parcel.
    p.oval("leather", (9, 0, 24), (9, 8, 10), sides=10, rings=6)
    p.beam("leather", (9, 0, 30), (9, 0, 36), 7, 3)
    p.beam("leather", (9, 0, 36), (11, 0, 40), 3, 5.5)
    p.beam("rope", (9, 0, 34), (9, 0, 36), 4.5, 4)
    p.beam("rope", (9, -4, 35), (11, -7, 30), 0.8)
    p.box("cream", (9, -8, 27), (14, -7, 31))
