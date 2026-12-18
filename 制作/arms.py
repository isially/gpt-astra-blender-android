"""Build the two manipulators, their fingers and the prop on the central rig."""

from math import cos, pi, sin

from chassis import (
    A,
    Art,
    B,
    Case,
    D,
    G,
    K,
    Paul,
    S,
    U,
    X,
    Y,
    Z,
    basis,
    block,
    bolt,
    cable,
    coll,
    cyl,
    done,
    grid,
    grip,
    group,
    joint,
    rod,
    sphere,
    support,
    trim,
    tube,
)
from mathutils import Vector as V


def add_arms():
    # Tangentially ribbed shoulder shells, parallel link manipulators
    for s in [1, -1]:
        coll("05     //     Left manipulator" if s > 0 else "06     //     Right manipulator")
        a0 = 24 if s == 1 else 35.15
        shoulder = V((s * 1.549, 0, 4.432))
        elbow = V((s * 1.349, -1.892, 3.053 if s == 1 else 3.376))
        wrist = V((0.259, -3.766, 3.99) if s == 1 else (-0.254, -3.643, 4.638))
        group("Humeral gimbal", a0, shoulder, X * s * 0.891, 1.18)
        sphere(shoulder, 0.47, B, n=42)
        joint(shoulder + X * s * 0.353, X * s, 0.394, True, 10)
        for j in [0, 1]:
            cyl(shoulder + X * s * (0.103 + j * 0.092), X, 0.475, 0.061, S if j else G)
        done()
        group(
            "Deltoid   /   07",
            a0 + 0.56,
            shoulder + Z * 0.34,
            (s * 0.403, 0, 0.656),
            1.369,
            spin=s * 16,
        )

        def cup(u, v):
            a = (u - 0.5) * 2.548 * s
            b = v * 1.689 - 0.182 + 0.225 * sin(u * pi) ** 5
            return shoulder + V(
                (s * 0.55 * cos(a) * cos(b), 0.64 * sin(a) * cos(b), 0.624 * sin(b))
            )

        grid(cup, 44, 32, Paul, 0.047, 8)
        trim(cup, 0.017, D)
        tube([cup(0.072 + 0.856 * i / 48, 0.072) for i in range(49)], 0.01, B)
        for u in [0.121, 0.879, 0.31, 0.69]:
            p = cup(u, 0.14)
            bolt(p, p - shoulder, 0.026)

        def inner(u, v):
            return shoulder + V(
                (
                    s * (-0.243 + (v - 0.5) * 0.421),
                    sin((u - 0.5) * 2.99) * 0.58,
                    0.56 * cos((u - 0.5) * 2.99),
                )
            )

        grid(inner, 36, 12, D, 0.037 * s, 6)
        done()
        for arm, (a, b, tm) in enumerate(
            [(shoulder, elbow, a0 + 1.32), (elbow, wrist, 28.16 if s == 1 else 39.34)]
        ):
            du = b - a
            lng = du.length
            u, v, z = basis(du, X * s)
            # v points up for right arm (-X outward) or down, depending on direction
            if v.z < 0:
                v = -v
            mid = (a + b) / 2
            group(
                "Radial shaft" if arm else "Upper arm   /   thrust rod",
                tm,
                mid,
                -U * 0.576 + X * s * 0.234,
                1.36,
            )
            rod(a, b, 0.145 if arm else 0.169, B, 40, 10)
            for i in [-1, 1]:
                q = v * i * (0.136 if arm else 0.175)
                rod(a + du * 0.122 + q, a + du * 0.882 + q, 0.089, S, 32)
                rod(a + du * 0.195 + q, a + du * 0.506 + q, 0.112, D, 32)
                for j in [0.204, 0.247, 0.48, 0.531, 0.811]:
                    cyl(a + du * j + q, z, 0.115, 0.034, G if j == 0.48 else A, n=28)
            for j in [0.137, 0.845]:
                cyl(a + du * j, z, 0.272 if arm else 0.288, 0.121, D)
                cyl(a + du * j + z * 0.047, z, 0.277 if arm else 0.293, 0.029, S)
            cable(
                a + v * 0.16,
                a + du * 0.22 + u * 0.319 - v * 0.047,
                a + du * 0.646 + u * 0.19,
                b,
                0.036,
                G,
                True,
            )
            done()
            group(
                "Radius   /   exoshell" if arm else "Humerus   /   exoshell",
                tm + 0.725,
                mid,
                u * 0.745,
                1.54,
                spin=-8 * s,
            )
            for direction in [1, -1]:
                for idx in [-1, 1]:
                    width = 0.135 if arm else 0.161

                    def cover(x, y):
                        t = 0.115 + 0.754 * x
                        taper = sin(x * pi) ** 0.59
                        span = (0.38 + 0.62 * taper) * (1 - 0.37 * x if arm else 1)
                        co = (0.071 + 0.074 * taper) * (0.72 if arm else 1)
                        return (
                            a
                            + du * t
                            + v * (idx * (co + (y - 0.5) * 2 * width * span + 0.056))
                            + u
                            * direction
                            * (0.103 + 0.144 * taper - 0.064 * abs(y * 2 - 1) ** 2 + 0.012 * idx)
                        )

                    grid(
                        cover,
                        36,
                        12,
                        Art
                        if idx > 0 and direction == 1 and s == -1
                        else A
                        if direction == 1
                        else D,
                        0.052 * (-s) * direction * idx,
                        6 if direction == 1 else 0,
                    )
                    trim(cover, 0.012, B)
                    if direction == 1:
                        for x in [0.113, 0.868]:
                            bolt(cover(x, 0.5), u, 0.026)
                        if idx < 0:
                            tube([cover(0.308 + 0.018 * i, 0.415) for i in range(22)], 0.023, B)
                            tube(
                                [cover(0.344 + 0.018 * i, 0.415) + u * 0.019 for i in range(15)],
                                0.009,
                                G,
                            )
            for idx in [-1, 1]:
                cable(
                    a + u * 0.078 + v * idx * 0.21,
                    a + du * 0.292 + v * idx * 0.471,
                    a + du * 0.63 + v * idx * 0.326,
                    b + v * idx * 0.118,
                    0.049,
                    D,
                )
            done()
            if arm == 0:
                group(
                    "Elbow   /   planetary drive",
                    tm + 1.292,
                    b,
                    (s * 0.724, 0, 0.074),
                    1.349,
                    spin=16 * s,
                )
                sphere(b, 0.346, B, 8)
                cyl(b, X, 0.361, 0.57, D, 0.047)
                joint(b + X * s * 0.256, X * s, 0.381, True, 10)
                joint(b - X * s * 0.244, -X * s, 0.286, False)
                done()
            else:
                group("Wrist   /   quick release", tm + 1.65, b, -U * 0.48 + Z * 0.256, 1.06)
                for j, r, m in [
                    (-0.29, 0.213, G),
                    (-0.234, 0.231, D),
                    (-0.164, 0.219, A),
                    (-0.099, 0.234, K),
                    (-0.045, 0.206, G),
                ]:
                    cyl(b + z * j, z, r, 0.061, m, 0.01, 40, 8 if m == D else 0)
                sphere(b + z * 0.064, 0.178, B)
                joint(b + u * 0.139, u, 0.156, False)
                done()
        # The two hands are built as separate moving rigs
        tm = 30.92 if s == 1 else 42.167
        parent = support if s == 1 else grip
        palm = V((0.118, -4.145, 4.111) if s == 1 else (-0.155, -4.028, 4.625))
        group("Palm   /   metacarpal", tm, palm, (-s * 0.271, -0.154, 0.11), 1.211, parent)
        rod(wrist, palm, 0.141, D, 28, 8)
        block(palm, (0.254, 0.461, 0.573), B, 0.105, wire=6)
        block(palm + X * s * 0.108, (0.371, 0.472, 0.089), D, 0.083, X * s, U)
        block(palm + X * s * 0.155, (0.311, 0.351, 0.038), S, 0.077, X * s, U)
        block(palm + X * s * 0.175, (0.245, 0.266, 0.029), D, 0.052, X * s, U)
        for i in [-1, 1]:
            bolt(palm + X * s * 0.199 + Z * i * 0.104, X * s, 0.022)
        for i in [-1, 0, 1]:
            block(
                palm + X * s * 0.194 + Z * 0.035 * i,
                (0.128, 0.017, 0.016),
                Y if not i else G,
                0.006,
                X * s,
                U,
            )
        done()
        for i in range(4):
            pt = palm + Z * (0.221 - i * 0.144) - U * 0.171
            joint1 = pt + V((s * 0.004, -0.241 if s == 1 else -0.189, 0.012))
            joint2 = joint1 + V((-s * 0.209, -0.051, 0.013))
            tip = joint2 + V((-s * 0.132, 0.104, -0.012))
            if i == 0 and s == -1:
                joint1 += V((0, -0.041, 0.031))
                joint2 += V((-0.061, -0.135, 0.037))
                tip += V((-0.075, -0.243, 0.012))
            group(
                "Digit %02d   /   phalanges" % (i + 1),
                tm + 0.819 + i * (0.369 if s == 1 else 0.506),
                pt,
                V((s * 0.16, -0.394, 0.061 - i * 0.04)),
                1.053,
                parent,
                spin=s * 31,
            )
            for j, (p, q) in enumerate(zip([pt, joint1, joint2], [joint1, joint2, tip])):
                d = q - p
                v = d.normalized().cross(Z) * (-s)
                mid = (p + q) / 2
                cyl(p, Z, 0.088, 0.123, D, 0.012, 24, 5 if j == 0 else 0)
                for k in [1, -1]:
                    cyl(p + Z * 0.061 * k, Z, 0.06, 0.013, G, 0.002, 20)
                    cyl(p + Z * 0.067 * k, Z, 0.038, 0.009, K, 0.001, 16)
                block(mid, (0.124, 0.125, d.length * 0.927), B, 0.035, d, v, 4 if j == 1 else 0)
                block(
                    mid + v * 0.054,
                    (0.115, d.length * 0.81, 0.057),
                    A if j == 0 else S,
                    0.023,
                    v,
                    Z,
                )
                block(mid + v * 0.083, (0.074, d.length * 0.524, 0.009), D, 0.018, v, Z)
                if j == 0:
                    bolt(mid + v * 0.091, v, 0.019)
            sphere(tip, 0.062, K, n=20)
            done()
        group("Thumb   /   opposition", tm + 2.11, palm, (s * 0.38, 0.27, 0.16), 1.049, parent)
        p = palm + U * 0.161 + Z * 0.055
        q = p + V((-s * 0.225, 0.012, 0.119))
        r = q + V((-s * 0.079, -0.228, 0.038))
        for a, b in [(p, q), (q, r)]:
            rod(a, b, 0.085, S, 24, 6)
            sphere(a, 0.098, B, n=20)
            block((a + b) / 2, (0.128, 0.142, (a - b).length * 0.785), D, 0.031, b - a, Z)
        sphere(r, 0.081, K, n=20)
        done()
    coll("07     //     Prop")
    group("Sidearm   /   chassis", 47.25, (0, -4.339, 4.99), (0, 0.036, 0.976), 1.04)
    block((0, -4.089, 4.603), (0.232, 0.279, 0.876), D, 0.059, Z + U * 0.155, X, 6)
    block((0, -4.079, 4.165), (0.252, 0.354, 0.105), B, 0.04)
    block((0, -4.504, 4.971), (0.298, 1.411, 0.191), B, 0.058, wire=6)
    block((0, -4.794, 4.924), (0.296, 0.668, 0.141), D, 0.035)
    tube(
        [V((0, -4.197, 4.582)), V((0, -4.58, 4.582)), V((0, -4.638, 4.654)), V((0, -4.673, 4.941))],
        0.039,
        D,
    )
    done()
    group("Sidearm   /   shroud", 47.717, (0, -4.583, 5.144), (0, -0.562, 0.587), 1.099)
    block((0, -4.566, 5.162), (0.341, 1.737, 0.314), D, 0.041, wire=8)
    block((0, -4.581, 5.307), (0.251, 1.639, 0.08), S, 0.025)
    block((0, -4.61, 5.326), (0.143, 1.612, 0.05), D, 0.019)
    for a in [3.864, 5.282]:
        block((0, -a, 5.391), (0.094, 0.132, 0.081), B, 0.017)
    for s in [-1, 1]:
        for j in range(6):
            for y in [-3.792, -5.045]:
                block(
                    (s * 0.172, y - 0.056 * j, 5.159),
                    (0.026, 0.205, 0.012),
                    K,
                    0.005,
                    s * X,
                    U + Z * 0.184,
                )
        for j in range(5):
            block((s * 0.151, -4.895 - 0.074 * j, 4.941), (0.034, 0.061, 0.015), B, 0.006, X * s, U)

        def label(u, v):
            return V((s * 0.172, -4.563 + (u - 0.5) * 0.843 * s, 5.166 + (v - 0.5) * 0.239))

        grid(label, 8, 4, Case)
        block((s * 0.174, -4.191, 5.21), (0.145, 0.053, 0.016), G, 0.012, s * X, U)
        bolt((s * 0.173, -4.934, 5.13), X * s, 0.029)
    for y, r, m in [(-5.44, 0.141, S), (-5.468, 0.119, B), (-5.488, 0.098, G), (-5.493, 0.083, K)]:
        cyl((0, y, 5.161), U, r, 0.029, m, 0.004)
    done()
