#!/usr/bin/env python3
# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.
"""Export fluid voxel faces as STL; this does not recover the original surface."""

import argparse
import math
from pathlib import Path
import xml.etree.ElementTree as ET


def export_stl(input_path, output_path, scale=1.0, *, overwrite=False):
    """Export fluid voxel boundary faces from an XML or GMY file to binary STL."""
    source = Path(input_path)
    destination = Path(output_path)
    if not source.is_file() or source.suffix.lower() not in (".xml", ".gmy"):
        raise ValueError("input must be an existing XML or GMY file")
    if destination.suffix.lower() != ".stl" or not destination.parent.is_dir():
        raise ValueError("output must end in .stl and its parent directory must exist")
    if destination.exists() and not overwrite:
        raise ValueError(
            "output already exists; choose a new filename or pass --overwrite"
        )
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("scale must be finite and positive")

    geometry_path = source
    voxel_size = 1.0
    origin = (0.0, 0.0, 0.0)
    if source.suffix.lower() == ".xml":
        try:
            root = ET.parse(source).getroot()
            data = root.find("geometry/datafile")
            voxel = root.find("simulation/voxel_size")
            position = root.find("simulation/origin")
            if voxel.get("units") != "m" or position.get("units") != "m":
                raise ValueError("voxel_size and origin must use metres")
            voxel_size = float(voxel.get("value"))
            text = position.get("value").strip()
            if not text.startswith("(") or not text.endswith(")"):
                raise ValueError(
                    "origin must be a parenthesised three-component vector"
                )
            origin = tuple(float(v) for v in text[1:-1].split(","))
            geometry_path = source.parent / data.attrib["path"]
        except (
            ET.ParseError,
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
        ) as error:
            raise ValueError(
                "invalid geometry metadata in XML: " + str(error)
            ) from error
        if not math.isfinite(voxel_size) or voxel_size <= 0:
            raise ValueError("voxel size must be finite and positive")
        if len(origin) != 3 or not all(math.isfinite(v) for v in origin):
            raise ValueError("origin must have three finite components")
        if not geometry_path.is_file():
            raise ValueError(
                "referenced geometry file does not exist: " + str(geometry_path)
            )

    import vtk
    from .GmyUnstructuredGridReader import GmyUnstructuredGridReader

    # Half-integer lattice corners share exactly representable coordinates.
    # Extract faces before physical scaling to avoid duplicate internal faces.
    geometry = GmyUnstructuredGridReader(str(geometry_path))
    geometry.Update()
    if geometry.GetOutputDataObject(0).GetNumberOfCells() == 0:
        raise ValueError("geometry has no fluid cells")
    surface = vtk.vtkDataSetSurfaceFilter()
    surface.SetInputConnection(geometry.GetOutputPort())
    triangles = vtk.vtkTriangleFilter()
    triangles.SetInputConnection(surface.GetOutputPort())
    transform = vtk.vtkTransform()
    transform.Translate(*(value * scale for value in origin))
    transform.Scale(*(voxel_size * scale for _ in range(3)))
    scaled = vtk.vtkTransformPolyDataFilter()
    scaled.SetTransform(transform)
    scaled.SetInputConnection(triangles.GetOutputPort())
    scaled.Update()

    writer = vtk.vtkSTLWriter()
    writer.SetInputConnection(scaled.GetOutputPort())
    writer.SetFileName(str(destination))
    writer.SetFileTypeToBinary()
    if writer.Write() != 1 or writer.GetErrorCode() != 0:
        raise RuntimeError("Could not write " + str(destination))
    return scaled.GetOutput().GetNumberOfCells()


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="hlb-gmy-to-stl",
        description=__doc__,
    )
    parser.add_argument(
        "input", type=Path, help="run XML (metres) or GMY (lattice units)"
    )
    parser.add_argument("output", type=Path, help="output STL file")
    parser.add_argument(
        "--scale",
        type=float,
        default=1.0,
        help="scale coordinates, e.g. 1000 for XML metres to STL millimetres",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="overwrite an existing output STL file",
    )
    args = parser.parse_args(argv)
    try:
        n_triangles = export_stl(
            args.input, args.output, args.scale, overwrite=args.overwrite
        )
    except ValueError as error:
        parser.error(str(error))
    units = "metres" if args.input.suffix.lower() == ".xml" else "lattice units"
    print(
        "Wrote {} triangles to {}; coordinates are {} multiplied by {}".format(
            n_triangles, args.output, units, args.scale
        )
    )


if __name__ == "__main__":
    main()
