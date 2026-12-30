"""Common Blender-only shadow, occlusion and local emitter integrator.

Distances use the scene drafting units. Callers supply normalized normals
and a BVH with objects outside the screen included.
"""

import math

from mathutils import Vector


def integrator(ray, sun, practicals, samples=28):
    dirs = []
    for i in range(samples):
        z = (i + 0.5) * 2 / samples - 1
        rr = math.sqrt(1 - z * z)
        a = (i + 0.23) * 2.399963
        dirs.append(Vector((math.cos(a) * rr, math.sin(a) * rr, z)))
    lights = [
        (sun + Vector((a, b, 0))).normalized()
        for a, b in ((-0.035, -0.02), (0.035, -0.02), (0, 0.04))
    ]

    def sample(p, n):
        startpoint = p + n * 0.15
        glow = 0.0
        for point, radius, power in practicals:
            delta = point - p
            if delta.length_squared >= radius * radius or delta.dot(n) <= 0:
                continue
            length = delta.length
            dm = delta.normalized()
            if ray(startpoint, dm, max(0.0, length - 0.28))[0] is None:
                glow += power * dm.dot(n) * (1 - length / radius) ** 1.8

        count = 0.0
        if n.dot(sun) > 0.0:
            for light in lights:
                if ray(startpoint, light, 2200)[0] is None:
                    count += 1.0
        direct = count / len(lights)
        oc, total = 0.0, 0.0
        for vector in dirs:
            cosine = vector.dot(n)
            if cosine < 0.08:
                continue
            total += cosine
            hit = ray(startpoint, vector, 36.0)[3]
            if hit is not None:
                oc += (1 - hit / 36.0) ** 1.5 * cosine
        return direct, 1 - oc / max(total, 0.001), glow

    return sample
