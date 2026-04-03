from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass

import numpy as np


@dataclass
class Track:
    track_id: int
    centroid: tuple[int, int]
    disappeared: int = 0


class CentroidTracker:
    """Simple tracker used for fallback tests and synthetic pipelines."""

    def __init__(self, max_disappeared: int = 20) -> None:
        self.next_object_id = 1
        self.max_disappeared = max_disappeared
        self.objects: OrderedDict[int, Track] = OrderedDict()

    def register(self, centroid: tuple[int, int]) -> None:
        self.objects[self.next_object_id] = Track(self.next_object_id, centroid)
        self.next_object_id += 1

    def deregister(self, object_id: int) -> None:
        del self.objects[object_id]

    def update(self, rects: list[tuple[int, int, int, int]]) -> OrderedDict[int, Track]:
        if len(rects) == 0:
            for object_id in list(self.objects.keys()):
                self.objects[object_id].disappeared += 1
                if self.objects[object_id].disappeared > self.max_disappeared:
                    self.deregister(object_id)
            return self.objects

        input_centroids = np.zeros((len(rects), 2), dtype="int")
        for i, (x1, y1, x2, y2) in enumerate(rects):
            input_centroids[i] = (int((x1 + x2) / 2.0), int((y1 + y2) / 2.0))

        if len(self.objects) == 0:
            for i in range(len(input_centroids)):
                self.register((int(input_centroids[i][0]), int(input_centroids[i][1])))
            return self.objects

        object_ids = list(self.objects.keys())
        object_centroids = [t.centroid for t in self.objects.values()]

        D = np.linalg.norm(np.array(object_centroids)[:, None] - input_centroids[None, :], axis=2)
        rows = D.min(axis=1).argsort()
        cols = D.argmin(axis=1)[rows]

        used_rows, used_cols = set(), set()
        for row, col in zip(rows, cols):
            if row in used_rows or col in used_cols:
                continue
            object_id = object_ids[row]
            self.objects[object_id].centroid = (int(input_centroids[col][0]), int(input_centroids[col][1]))
            self.objects[object_id].disappeared = 0
            used_rows.add(row)
            used_cols.add(col)

        unused_rows = set(range(D.shape[0])) - used_rows
        unused_cols = set(range(D.shape[1])) - used_cols

        if D.shape[0] >= D.shape[1]:
            for row in unused_rows:
                object_id = object_ids[row]
                self.objects[object_id].disappeared += 1
                if self.objects[object_id].disappeared > self.max_disappeared:
                    self.deregister(object_id)
        else:
            for col in unused_cols:
                self.register((int(input_centroids[col][0]), int(input_centroids[col][1])))

        return self.objects
