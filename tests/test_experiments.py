import json
import pytest
from common.data import synthetic_case
from experiments.run import run_case


def test_run_records_provenance_and_refuses_overwrite(tmp_path):
    case = synthetic_case(12, 2, 1, 42)
    frame = run_case(*case, ['EMAD', 'ODB'], tmp_path, 42, {'kind': 'synthetic'})
    assert len(frame) == 2
    manifest = json.loads((tmp_path / 'manifest.json').read_text())
    assert manifest['paper_reproduction'] is False
    assert len(manifest['input_sha256']) == 64
    with pytest.raises(FileExistsError):
        run_case(*case, ['EMAD'], tmp_path, 42, {'kind': 'synthetic'})
