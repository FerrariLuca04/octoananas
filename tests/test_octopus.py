"""Utilità di conversione dei parametri Octopus."""

import pytest
import octoananas as oa


def test_select_inside_format_and_limits():
    assert oa.toml_select_inside("baselineslope", "slope", -.012345, .012345, digits=3) == \
        '["module","baselineslope","slope",[-0.0123],[0.0123]]'
    with pytest.raises(ValueError):
        oa.toml_select_inside("baseline", "RMS", 2, 1)


def test_find_processed(tmp_path):
    path = tmp_path / "Processed_20261021T172610_000386_14.root"
    path.write_bytes(b"dummy")
    assert oa.find_processed(tmp_path, "000386", 14) == path
    assert oa.find_processed(tmp_path, "000386", 14, "20261021T172610") == path
    with pytest.raises(FileNotFoundError):
        oa.find_processed(tmp_path, "nonexistent", 14)
    (tmp_path / "Processed_20261022T000000_000386_14.root").write_bytes(b"dummy")
    with pytest.raises(ValueError):
        oa.find_processed(tmp_path, "000386", 14)
