"""Persisted background brush strokes, applied before vector text is painted."""
import math
import cv2
import numpy as np


def validate_strokes(strokes, width, height):
    if not isinstance(strokes, list) or len(strokes) > 1000:
        raise ValueError('擦除笔画过多。')
    total = 0
    for stroke in strokes:
        if not isinstance(stroke, dict):
            raise ValueError('无效擦除笔画。')
        radius, points = stroke.get('radius'), stroke.get('points')
        if type(radius) not in (int, float) or not math.isfinite(radius) or not 1 <= radius <= 100:
            raise ValueError('笔刷半径必须为 1–100 像素。')
        if not isinstance(points, list) or not points:
            raise ValueError('无效笔刷路径。')
        total += len(points)
        if total > 100000:
            raise ValueError('笔刷路径过长。')
        for point in points:
            if (not isinstance(point, list) or len(point) != 2
                    or any(type(v) not in (int, float) or not math.isfinite(v) for v in point)
                    or not 0 <= point[0] <= width or not 0 <= point[1] <= height):
                raise ValueError('笔刷路径超出画面。')


def retouch_background(image, strokes):
    validate_strokes(strokes, image.shape[1], image.shape[0])
    if not strokes:
        return image
    mask = np.zeros(image.shape[:2], np.uint8)
    for stroke in strokes:
        radius = max(1, round(stroke['radius']))
        points = [tuple(round(v) for v in p) for p in stroke['points']]
        for point in points:
            cv2.circle(mask, point, radius, 255, -1)
        for a, b in zip(points, points[1:]):
            cv2.line(mask, a, b, 255, radius * 2)
    if np.all(mask):
        raise ValueError('请保留部分背景，供擦除工具采样。')
    return cv2.inpaint(image, mask, 5, cv2.INPAINT_TELEA)
