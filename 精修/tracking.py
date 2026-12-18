from base import *
from scipy.ndimage import gaussian_filter1d

cv.setNumThreads(4)


def pose(x, y, h, angle=0, aspect=1, shear=0):
    a = math.radians(angle)
    return np.array(
        [
            [cos(a) * h * aspect, -sin(a) * h + shear * h, x],
            [sin(a) * h * aspect, cos(a) * h, y],
            [0, 0, 1.0],
        ]
    )


def luma(frame):
    a = cv.cvtColor(frames[frame], cv.COLOR_BGR2GRAY)
    return cv.addWeighted(a, 1.57, cv.GaussianBlur(a, (15, 15), 3), -0.8, 10)


def march(start, end, init, region=0.81, w=29):
    p = init.copy()
    step = 1 if start < end else -1
    prev = luma(start)
    poses = {start: init}
    for f in range(start + step, end + step, step):
        cur = luma(f)
        x, y = p[:2, 2].round().astype(int)
        sz = np.linalg.norm(p[:2, 1])
        mask = np.zeros(prev.shape, "uint8")
        cv.circle(mask, (x, y), int(max(34, region * sz)), 255, -1)
        pts = cv.goodFeaturesToTrack(prev, 120, 0.008, max(3, sz * 0.042), mask=mask, blockSize=5)
        if pts is None or len(pts) < 6:
            break
        win = (w, w)
        dst, ok, _ = cv.calcOpticalFlowPyrLK(prev, cur, pts, None, winSize=win, maxLevel=4)
        back, ok2, _ = cv.calcOpticalFlowPyrLK(cur, prev, dst, None, winSize=win, maxLevel=4)
        keep = (ok * ok2).ravel().astype(bool) & (np.linalg.norm(back - pts, axis=2).ravel() < 1.4)
        if keep.sum() < 5:
            break
        src, tgt = pts[keep], dst[keep]
        M, k = cv.estimateAffine2D(
            src,
            tgt,
            method=cv.RANSAC,
            ransacReprojThreshold=1.88,
            maxIters=1800,
            confidence=0.996,
            refineIters=10,
        )
        if M is None:
            break
        if np.linalg.det(M[:, :2]) < 0.55 or np.linalg.det(M[:, :2]) > 1.58 or k.sum() < 10:
            M, k = cv.estimateAffinePartial2D(src, tgt, method=cv.RANSAC, ransacReprojThreshold=2.0)
        p = np.vstack((M, [0, 0, 1])) @ p
        poses[f] = p.copy()
        prev = cur
    return poses


def track(anchors, start, end, region=0.81, w=29):
    keys = sorted(anchors)
    M = {}
    for k, f in enumerate(keys):
        if not k:
            M.update(march(f, start, anchors[f], region, w))
        if k == len(keys) - 1:
            M.update(march(f, end, anchors[f], region, w))
        else:
            nxt = keys[k + 1]
            a = march(f, nxt, anchors[f], region, w)
            b = march(nxt, f, anchors[nxt], region, w)
            for j in range(f, nxt + 1):
                t = (j - f) / (nxt - f)
                t = t * t * (3 - 2 * t)
                if j in a and j in b:
                    M[j] = a[j] * (1 - t) + b[j] * t
                elif j in a:
                    M[j] = a[j]
                elif j in b:
                    M[j] = b[j]
                else:
                    M[j] = anchors[f] * (1 - t) + anchors[nxt] * t
    return dict(sorted(M.items()))


def coords(M, i):
    t = M[i]
    return np.round(
        [
            *t[:2, 2],
            np.linalg.norm(t[:2, 0]),
            np.linalg.norm(t[:2, 1]),
            np.degrees(np.arctan2(t[1, 0], t[0, 0])),
            np.degrees(np.arctan2(-t[0, 1], t[1, 1])),
        ],
        1,
    )


def see(M, ids, fn, nx=5, w=248, zoom=2.2):
    data = []
    for i in ids:
        if i not in M:
            continue
        p = M[i]
        x, y = p[:2, 2]
        sz = np.linalg.norm(p[:2, 1])
        a = frames[i].copy()
        q = (p @ np.array([[-0.29, 0.29, 0.29, -0.29], [-0.5, -0.5, 0.5, 0.5], [1] * 4]))[:2].T
        cv.polylines(a, [q.astype("int32")], True, (244, 255, 0), 1, cv.LINE_AA)
        cv.circle(a, (round(x), round(y)), 2, (0, 255, 255), -1)
        r = w / max(70, sz * zoom)
        patch = cv.warpAffine(a, np.array([[r, 0, w / 2 - x * r], [0, r, w / 2 - y * r]]), (w, w))
        data.append((i, patch))
    sheet(data, nx, w, "qa/" + fn + ".jpg")


def smooth(M, sig=0.71):
    keys = sorted(M)
    a = np.array([M[k] for k in keys])
    sm = gaussian_filter1d(a, sig, axis=0)
    sm[:, 0:2, 2] = a[:, 0:2, 2] * 0.56 + sm[:, 0:2, 2] * 0.44
    return dict(zip(keys, sm))


def save(M, fn):
    np.savez("track/" + fn + ".npz", **{str(k): v for k, v in M.items()})


if __name__ == "__main__":
    a = track({1486: pose(1108, 462, 151, 9, 0.99)}, 1441, 1785, 0.81, 29)
    print(len(a), min(a), max(a))
    for i in range(1441, 1785, 12):
        if i in a:
            print(i, coords(a, i))
    see(
        a,
        [
            1441,
            1447,
            1456,
            1468,
            1475,
            1486,
            1490,
            1496,
            1503,
            1510,
            1518,
            1526,
            1535,
            1546,
            1558,
            1566,
            1578,
            1588,
            1598,
            1606,
            1616,
            1628,
            1638,
            1650,
            1656,
            1665,
            1677,
            1683,
            1696,
            1705,
            1714,
            1722,
            1738,
            1755,
            1774,
        ],
        "track_v1",
        7,
        191,
        2.4,
    )
    save(smooth(a), "helmet")
