from src.tracker import CentroidTracker


def test_tracker_register_and_track():
    tr = CentroidTracker(max_disappeared=2)
    tracks = tr.update([(0, 0, 10, 10)])
    assert len(tracks) == 1
    tid = next(iter(tracks.keys()))

    tracks = tr.update([(2, 2, 12, 12)])
    assert tracks[tid].centroid == (7, 7)


def test_tracker_deregister_after_disappearing():
    tr = CentroidTracker(max_disappeared=1)
    tr.update([(0, 0, 10, 10)])
    tr.update([])
    tracks = tr.update([])
    assert len(tracks) == 0
