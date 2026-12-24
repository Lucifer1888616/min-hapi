"""A tiny orthographic software renderer for posed 3D figures.

Shapes are sphere-swept capsules and ellipsoids, z-buffered per sphere impostor,
lit, then reduced to indexed pixels with ordered dithering.  World units are
output pixels; +x is forward, +y is up, +z is toward the camera.
"""
import numpy as np
from .palette import BAYER4

SS = 2  # supersampling factor


class Canvas:
    def __init__(self, width, height, axis_x, axis_y, yaw=0.0, ss=SS):
        self.w, self.h = width, height
        self.ax, self.ay = axis_x, axis_y
        self.ss = ss
        self.part = 0  # id of the body part being drawn, for seam lines
        W, H = width * ss, height * ss
        self.pid = np.zeros((H, W), np.int16)
        self.z = np.full((H, W), -1e9, np.float32)
        self.n = np.zeros((H, W, 3), np.float32)
        self.pos = np.zeros((H, W, 3), np.float32)
        self.mat = np.zeros((H, W), np.int16)  # 0 = empty
        self.glow = np.zeros((H, W), np.float32)
        self.materials = [None]
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        self.rot = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)

    def mid(self, name):
        if name not in self.materials:
            self.materials.append(name)
        return self.materials.index(name)

    def _tf(self, p):
        return self.rot @ np.asarray(p, np.float32)

    def ellipsoid(self, center, radii, mat, angle=0.0, local=True, emit=0.0):
        """radii=(rx, ry, rz); angle rotates the ellipsoid in the x/y plane."""
        c = self._tf(center) if local else np.asarray(center, np.float32)
        self._stamp(c, radii, self.mid(mat), angle, emit)

    def sphere(self, center, r, mat, **kw):
        self.ellipsoid(center, (r, r, r), mat, **kw)

    def _stamp(self, c, radii, mid, angle, emit):
        rx, ry, rz = (max(0.4, float(v)) for v in radii)
        cx = (self.ax + float(c[0])) * self.ss
        cy = (self.ay - float(c[1])) * self.ss
        ext = max(rx, ry) * self.ss
        H, W = self.z.shape
        x0, x1 = max(0, int(cx - ext)), min(W, int(cx + ext) + 2)
        y0, y1 = max(0, int(cy - ext)), min(H, int(cy + ext) + 2)
        if x0 >= x1 or y0 >= y1:
            return
        xs = (np.arange(x0, x1, dtype=np.float32) + 0.5 - cx) / self.ss
        ys = -(np.arange(y0, y1, dtype=np.float32) + 0.5 - cy) / self.ss
        X, Y = np.meshgrid(xs, ys)
        if angle:
            ca, sa = np.cos(np.radians(angle)), np.sin(np.radians(angle))
            U, V = X * ca + Y * sa, -X * sa + Y * ca
        else:
            U, V = X, Y
        q = (U / rx) ** 2 + (V / ry) ** 2
        inside = q <= 1.0
        if not inside.any():
            return
        depth = np.sqrt(np.clip(1.0 - q, 0, 1)) * rz + float(c[2])
        zb = self.z[y0:y1, x0:x1]
        m = inside & (depth > zb)
        if not m.any():
            return
        zb[m] = depth[m]
        nu = U / (rx * rx)
        nv = V / (ry * ry)
        nz = (depth - float(c[2])) / (rz * rz)
        if angle:
            nu, nv = nu * ca - nv * sa, nu * sa + nv * ca
        norm = np.sqrt(nu * nu + nv * nv + nz * nz) + 1e-6
        n = np.stack([nu / norm, nv / norm, nz / norm], -1)
        self.n[y0:y1, x0:x1][m] = n[m]
        p = np.stack([X + float(c[0]), Y + float(c[1]), depth], -1)
        self.pos[y0:y1, x0:x1][m] = p[m]
        self.mat[y0:y1, x0:x1][m] = mid
        self.glow[y0:y1, x0:x1][m] = emit
        self.pid[y0:y1, x0:x1][m] = self.part

    def capsule(self, p0, p1, r0, r1, mat, emit=0.0, step=0.7):
        a, b = self._tf(p0), self._tf(p1)
        mid = self.mid(mat)
        length = float(np.linalg.norm((b - a)[:2])) + abs(float(b[2] - a[2])) * 0.5
        n = max(2, int(length / step) + 1)
        for i in range(n):
            t = i / (n - 1)
            r = r0 + (r1 - r0) * t
            self._stamp(a + (b - a) * t, (r, r, r), mid, 0.0, emit)

    def chain(self, pts, radii, mat, **kw):
        for i in range(len(pts) - 1):
            self.capsule(pts[i], pts[i + 1], radii[i], radii[i + 1], mat, **kw)

    def resolve(self, pal, textures=None, light=(-0.35, 0.65, 0.68), rim=(0.9, 0.2, -0.1),
                outline=True, seed=7, grain=0.035, seams=False):
        """Return (indexed uint8 image, axis_x, axis_y) cropped to content."""
        textures = textures or {}
        L = np.asarray(light, np.float32)
        L = L / np.linalg.norm(L)
        R = np.asarray(rim, np.float32)
        R = R / np.linalg.norm(R)
        diff = np.clip(self.n @ L, 0, 1)
        nz = np.clip(self.n[..., 2], 0, 1)
        half = L + np.array([0, 0, 1], np.float32)
        half /= np.linalg.norm(half)
        spec = np.clip(self.n @ half, 0, 1) ** 24
        rimlight = np.clip(self.n @ R, 0, 1) * (1 - nz) ** 2
        val = 0.10 + 0.74 * diff + 0.55 * rimlight
        # cheap contact shadow: darken where a neighbour is much closer to camera
        occ = np.zeros_like(val)
        for dy, dx in ((-5, -3), (-3, 4), (4, -4)):
            nb = np.roll(np.roll(self.z, dy, 0), dx, 1)
            occ += ((nb - self.z) > 3.0).astype(np.float32)
        val *= 1.0 - 0.13 * occ
        for name, spec_w, fn in (
                (m, textures.get(m, (0.0, None))[0], textures.get(m, (0.0, None))[1])
                for m in self.materials[1:]):
            sel = self.mat == self.materials.index(name)
            if fn is not None:
                val[sel] += fn(self.pos[sel])
            if spec_w:
                val[sel] += spec[sel] * spec_w
        rng = np.random.default_rng(seed)
        H, W = self.h, self.w
        # downsample: majority coverage, mean value, dominant material
        def blocks(a):
            k = self.ss
            return a.reshape(H, k, W, k).swapaxes(1, 2).reshape(H, W, k * k)
        mats, vals, glows = blocks(self.mat), blocks(val), blocks(self.glow)
        zs = blocks(self.z)
        cover = (mats > 0).sum(-1)
        front = np.argmax(zs, -1)[..., None]
        domm = np.take_along_axis(mats, front, -1)[..., 0]
        filled = cover >= (self.ss * self.ss + 1) // 2
        weight = (mats == domm[..., None])
        v = (vals * weight).sum(-1) / np.maximum(weight.sum(-1), 1)
        g = glows.max(-1)
        v = v + rng.normal(0, grain, v.shape)  # film-grain, "digitised" feel
        bay = np.tile(BAYER4, (H // 4 + 1, W // 4 + 1))[:H, :W]
        out = np.zeros((H, W), np.uint8)
        for i, name in enumerate(self.materials):
            if i == 0:
                continue
            sel = filled & (domm == i)
            r = pal.ramps[name]  # (first, count), or an explicit list of indices
            ramp = np.asarray(r) if isinstance(r, list) else np.arange(r[0], r[0] + r[1])
            n = len(ramp)
            level = np.clip(v[sel], 0, 1) * (n - 1)
            level = np.where(g[sel] > 0, (n - 1) - (bay[sel] < 0.35) * (g[sel] < 1), level)
            # narrow dither band: flat areas stay flat, transitions are dithered
            frac = level - np.floor(level)
            frac = np.clip((frac - 0.25) * 2.0, 0, 1)
            out[sel] = ramp[np.minimum(n - 1, (np.floor(level) + (frac > bay[sel])).astype(int))]
        part = np.take_along_axis(blocks(self.pid), front, -1)[..., 0]
        depth = np.take_along_axis(zs, front, -1)[..., 0]
        if seams:
            # a dark line on the farther side wherever one part passes over another
            line = np.zeros_like(filled)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                near = np.roll(np.roll(depth, dy, 0), dx, 1)
                other = np.roll(np.roll(part, dy, 0), dx, 1)
                nf = np.roll(np.roll(filled, dy, 0), dx, 1)
                line |= filled & nf & (other != part) & (near - depth > 1.6)
            out[line] = 1
        self.last_part = np.where(filled, part, -1)
        if outline:
            dark = 1 if "ink" not in pal.ramps else pal.ramps["ink"][0]
            f = out > 0
            edge = ~f & (np.roll(f, 1, 0) | np.roll(f, -1, 0) | np.roll(f, 1, 1) | np.roll(f, -1, 1))
            out[edge] = dark
        ys, xs = np.nonzero(out)
        if len(xs) == 0:
            return np.zeros((1, 1), np.uint8), 0, 0
        self.crop = (int(xs.min()), int(ys.min()))
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        return out[y0:y1, x0:x1], int(self.ax - x0), int(self.ay - y0)
