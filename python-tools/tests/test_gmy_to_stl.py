# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.

from pathlib import Path

import pytest
import vtk

from hlb.converters.GmyToStl import export_stl, main

EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "examples"


def test_gmy_to_stl_from_xml_and_gmy_and_overwrite(tmp_path):
    xml_input = EXAMPLES_DIR / "first-run.xml"
    gmy_input = EXAMPLES_DIR / "first-run.gmy"
    out_stl = tmp_path / "voxel.stl"

    n_tri = export_stl(xml_input, out_stl)
    assert n_tri > 0
    assert out_stl.is_file()

    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(out_stl))
    reader.Update()
    assert reader.GetOutput().GetNumberOfCells() == n_tri

    # Refuses existing output by default; succeeds with overwrite=True.
    with pytest.raises(ValueError, match="output already exists"):
        export_stl(gmy_input, out_stl)
    n_tri_gmy = export_stl(gmy_input, out_stl, overwrite=True)
    assert n_tri_gmy == n_tri


def test_gmy_to_stl_cli_help_and_errors(tmp_path, capsys):
    with pytest.raises(SystemExit) as help_exit:
        main(["--help"])
    assert help_exit.value.code == 0
    assert "--overwrite" in capsys.readouterr().out

    with pytest.raises(SystemExit) as bad:
        main([str(tmp_path / "missing.gmy"), str(tmp_path / "out.stl")])
    assert bad.value.code == 2
