"""Group near-duplicate images (augmented copies, overlapping shots) so a group never spans two splits.

Method: ORB keypoints -> FLANN-LSH candidate search (image and its mirror) ->
RANSAC affine verification -> union-find.
"""
import collections

import cv2
import numpy as np


def _features(gray, orb):
    kp, d = orb.detectAndCompute(gray, None)
    if d is None:
        return np.zeros((0, 2), np.float32), np.zeros((0, 32), np.uint8)
    return np.float32([k.pt for k in kp]), d


def find(parent, i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def group_images(paths, min_inliers=25, min_ratio=0.45, candidates=25, log=None):
    """Return a group id per path."""
    cv2.setRNGSeed(0)
    cv2.setNumThreads(1)
    orb = cv2.ORB_create(nfeatures=400, fastThreshold=10)
    feats, mirrored = [], []
    for p in paths:
        g = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
        g = cv2.resize(g, (384, 384))
        feats.append(_features(g, orb))
        mirrored.append(_features(cv2.flip(g, 1), orb))

    index = cv2.FlannBasedMatcher(dict(algorithm=6, table_number=8, key_size=18, multi_probe_level=1),
                                  dict(checks=32))
    index.add([f[1] for f in feats])
    index.train()
    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
    parent = list(range(len(paths)))

    for i in range(len(paths)):
        votes = collections.Counter()
        for _, d in (feats[i], mirrored[i]):
            if not len(d):
                continue
            for ms in index.knnMatch(d, k=4):
                for j in {m.imgIdx for m in ms if m.distance < 50}:
                    if j != i:
                        votes[j] += 1
        for j, v in votes.most_common(candidates):
            if v < min_inliers or find(parent, i) == find(parent, j):
                continue
            for pts, d in (feats[i], mirrored[i]):
                pj, dj = feats[j]
                if len(d) < 2 or len(dj) < 2:
                    continue
                good = [p[0] for p in matcher.knnMatch(d, dj, k=2)
                        if len(p) == 2 and p[0].distance < 0.8 * p[1].distance]
                if len(good) < min_inliers:
                    continue
                M, inl = cv2.estimateAffine2D(pts[[m.queryIdx for m in good]], pj[[m.trainIdx for m in good]],
                                              ransacReprojThreshold=4.0)
                if M is not None and inl.sum() >= min_inliers and inl.mean() >= min_ratio:
                    parent[find(parent, i)] = find(parent, j)
                    break
        if log and i % 200 == 0:
            log(f"dedup {i}/{len(paths)}")
    return [find(parent, i) for i in range(len(paths))]
