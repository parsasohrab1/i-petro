import numpy as np

from research.s_pet_intellilift.train_event_type import _json_default


def test_event_type_json_encoder_handles_numpy_scalars_and_arrays():
    assert _json_default(np.int64(4)) == 4
    assert _json_default(np.float32(0.25)) == float(np.float32(0.25))
    assert _json_default(np.array([1, 2], dtype=np.int64)) == [1, 2]
    assert _json_default(np.bool_(True)) is True
