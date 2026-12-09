import json
import subprocess
import sys

import cv2
import numpy as np

cv2.setNumThreads(1)
SIZE = (480, 270)
RATE = 25

def assess(engine, source, start, duration):
    args = [engine, '-v', 'error', '-nostdin', '-threads', '2', '-ss', str(start), '-i', source,
            '-t', str(duration), '-map', '0:V:0', '-an', '-filter_threads', '1', '-vf',
            f'fps={RATE},scale={SIZE[0]}:{SIZE[1]}:flags=area,format=gray', '-c:v', 'rawvideo',
            '-threads', '1', '-f', 'rawvideo', '-']
    raw = subprocess.check_output(args)
    images = np.frombuffer(raw, np.uint8).reshape(-1, SIZE[1], SIZE[0])
    if len(images) < 12:
        return dict(status='短镜头', offsets=[])
    mask = np.zeros_like(images[0])
    mask[8:146, 8:-8] = 255
    mask[100:-16, 8:80] = 255
    mask[100:-16, -80:-8] = 255
    deltas = [np.zeros(2)]
    confidence = [True]
    rotation = [0.]
    for prev, cur in zip(images[:-1], images[1:]):
        motion = np.zeros(2)
        conf, angle = False, 0.
        points = cv2.goodFeaturesToTrack(prev, 130, .012, 9, mask=mask)
        if points is not None and len(points) >= 14:
            target, status, err = cv2.calcOpticalFlowPyrLK(prev, cur, points, None, winSize=(19,19), maxLevel=2)
            keep = (status.ravel() == 1) & (err.ravel() < 22)
            a, b = points[keep].reshape(-1, 2), target[keep].reshape(-1, 2)
            if len(a) >= 12:
                mat, inliers = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC,
                    ransacReprojThreshold=1.35, maxIters=170, confidence=.97)
                if mat is not None:
                    selected = a[inliers.ravel() == 1]
                    conf = len(selected) / len(a) >= .67 and len(selected) >= 10 and np.ptp(selected[:,0]) >= 140
                    if conf:
                        center = np.array(SIZE) / 2
                        motion = mat @ np.append(center, 1) - center
                        angle = np.arctan2(mat[1,0], mat[0,0])
        deltas.append(motion)
        confidence.append(conf)
        rotation.append(angle)
    cumulative = np.cumsum(deltas, axis=0)
    radius = 5
    axis = np.arange(-radius, radius + 1)
    weights = np.exp(-axis**2 / (2 * 2.6**2))
    weights /= weights.sum()
    extrapolated = np.concatenate([2*cumulative[:1]-cumulative[1:radius+1][::-1],
                                    cumulative, 2*cumulative[-1:]-cumulative[-radius-1:-1][::-1]])
    smooth = np.column_stack([np.convolve(extrapolated[:, i], weights, mode='valid') for i in (0,1)])
    offsets = cumulative - smooth
    amplitudes = np.linalg.norm(offsets, axis=1)
    step = np.linalg.norm(deltas, axis=1)
    accel = np.linalg.norm(np.diff(deltas, axis=0), axis=1)
    ratio = float(np.mean(confidence))
    p95 = float(np.quantile(amplitudes, .95))
    fast = float(np.quantile(accel, .90))
    peak = float(np.max(amplitudes))
    settle = int(np.sum(amplitudes > 1.5))
    # Measurements are in 480×270 reference pixels. Favor leaving composition
    # intact when there is weak correspondence or movement is mainly rotational.
    status = '原构图'
    if ratio >= .84 and p95 >= 1.25 and fast >= .7 and settle >= 5 and peak >= 2:
        status = '轻抖候选'
    if status == '轻抖候选' and (peak > 7.5 or max(step) > 17 or np.quantile(np.abs(rotation), .95) > .012):
        status = '需回看'
    elif ratio < .72 and peak >= 2.3:
        status = '需回看'
    return dict(status=status, offsets=offsets.round(3).tolist(), confidence=round(ratio,3),
                jitter95=round(p95,3), peak=round(peak,3), fast=round(fast,3),
                frameCount=len(images), maxStep=round(float(np.max(step)),3))

if __name__ == '__main__':
    print(json.dumps(assess(sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])), ensure_ascii=False))
