#!/usr/bin/env python3
# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.
"""Export extraction files as a ParaView VTU time series and PVD collection."""

import argparse
import itertools
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np
import vtk
from vtk.util.numpy_support import (
    numpy_to_vtk,
    numpy_to_vtkIdTypeArray,
    vtk_to_numpy,
)

from ..parsers.extraction import ExtractedProperty

_VTK_ID_DTYPE = vtk_to_numpy(vtk.vtkIdTypeArray()).dtype
# vtkVoxel numbers corners with x changing fastest, followed by y and z.
_VOXEL_CORNER_DELTAS = np.array(
    [(x, y, z) for z, y, x in itertools.product((-1, 1), repeat=3)],
    dtype=np.int64,
)
_DATA_MODES = ("ascii", "binary", "appended", "xdmf")
# Map vtkVoxel corner order (x fastest) to XDMF Hexahedron vertex order
# (counter-clockwise bottom face then top face).
_VOXEL_TO_HEX_ORDER = np.array([0, 1, 3, 2, 4, 5, 7, 6], dtype=np.int64)


def _voxel_mesh_arrays(coordinates, voxel_size, origin):
    """Return deduplicated point positions (M, 3) and voxel corner indices (N, 8)."""
    coords = np.asarray(coordinates, dtype=np.int64)
    n_cells = len(coords)
    all_corners = (2 * coords[:, None, :] + _VOXEL_CORNER_DELTAS[None, :, :]).reshape(
        -1, 3
    )
    unique_corners, inverse = np.unique(all_corners, axis=0, return_inverse=True)
    positions = np.asarray(origin, dtype=np.float64) + (
        0.5 * float(voxel_size)
    ) * unique_corners.astype(np.float64)
    return positions, inverse.reshape(n_cells, 8)


def _voxel_grid(coordinates, voxel_size, origin):
    """Share corners in integer lattice coordinates, then scale to metres."""
    positions, voxel_corners = _voxel_mesh_arrays(coordinates, voxel_size, origin)
    n_cells = len(voxel_corners)

    points = vtk.vtkPoints()
    points.SetData(
        numpy_to_vtk(np.ascontiguousarray(positions, dtype=np.float64), deep=True)
    )

    offsets = numpy_to_vtkIdTypeArray(
        np.ascontiguousarray(np.arange(0, 8 * n_cells + 1, 8, dtype=_VTK_ID_DTYPE)),
        deep=True,
    )
    connectivity = numpy_to_vtkIdTypeArray(
        np.ascontiguousarray(
            voxel_corners.reshape(-1).astype(_VTK_ID_DTYPE, copy=False)
        ),
        deep=True,
    )
    cell_array = vtk.vtkCellArray()
    cell_array.SetData(offsets, connectivity)

    # Pass an explicit vtkUnsignedCharArray rather than scalar vtk.VTK_VOXEL:
    # VTK 9.6 creates a vtkConstantArray for the scalar overload, which lacks a
    # vtkArrayIterator and segfaults in vtkXMLUnstructuredGridWriter ASCII mode.
    cell_types = numpy_to_vtk(
        np.full(n_cells, vtk.VTK_VOXEL, dtype=np.uint8),
        deep=True,
        array_type=vtk.VTK_UNSIGNED_CHAR,
    )

    grid = vtk.vtkUnstructuredGrid()
    grid.SetPoints(points)
    grid.SetCells(cell_types, cell_array)
    return grid


def _xdmf_number_type(dtype):
    kind = dtype.kind
    if kind == "f":
        return "Float", str(dtype.itemsize)
    if kind == "i":
        return "Int", str(dtype.itemsize)
    if kind == "u":
        return "UInt", str(dtype.itemsize)
    raise ValueError("unsupported array dtype for XDMF export: {!r}".format(dtype))


def _export_xdmf(
    extraction,
    selected,
    prefix,
    step_length,
    overwrite,
):
    """Write a static-mesh XDMF time series (.xdmf + _mesh.bin + _fields.bin)."""
    xdmf_path = prefix.parent / (prefix.name + ".xdmf")
    mesh_bin = prefix.parent / (prefix.name + "_mesh.bin")
    fields_bin = prefix.parent / (prefix.name + "_fields.bin")
    if not overwrite:
        for path in (xdmf_path, mesh_bin, fields_bin):
            if path.exists():
                raise ValueError("output already exists: " + str(path))

    first_index = selected[0][0]
    first = extraction.GetByIndex(first_index)
    first_grid = np.asarray(first.grid, dtype=np.int64)
    if len(np.unique(first_grid, axis=0)) != len(first_grid):
        raise ValueError("extraction contains duplicate grid coordinates")

    positions, voxel_corners = _voxel_mesh_arrays(
        first_grid, extraction.voxelSizeMetres, extraction.originMetres
    )
    hex_conn = np.ascontiguousarray(
        voxel_corners[:, _VOXEL_TO_HEX_ORDER], dtype=np.int64
    )
    positions_c = np.ascontiguousarray(positions, dtype=np.float64)
    n_points = len(positions_c)
    n_cells = len(hex_conn)
    endian = "Little" if sys.byteorder == "little" else "Big"

    prefix.parent.mkdir(parents=True, exist_ok=True)
    written_files = []
    try:
        with mesh_bin.open("wb") as mesh_out:
            pts_seek = mesh_out.tell()
            mesh_out.write(positions_c.tobytes())
            conn_seek = mesh_out.tell()
            mesh_out.write(hex_conn.tobytes())
        written_files.append(mesh_bin)

        root = ET.Element("Xdmf", Version="3.0")
        domain = ET.SubElement(root, "Domain")
        collection = ET.SubElement(
            domain,
            "Grid",
            Name="TimeSeries",
            GridType="Collection",
            CollectionType="Temporal",
        )

        coordinates = None
        with fields_bin.open("wb") as fields_out:
            written_files.append(fields_bin)
            for frame_idx, (src_index, time) in enumerate(selected):
                data = first if frame_idx == 0 else extraction.GetByIndex(src_index)
                if frame_idx == 0 or np.array_equal(data.grid, first_grid):
                    order = None
                else:
                    if coordinates is None:
                        coordinates = [tuple(int(c) for c in row) for row in first_grid]
                        coord_set = set(coordinates)
                    row_indices = {
                        tuple(int(c) for c in row): i for i, row in enumerate(data.grid)
                    }
                    if (
                        len(row_indices) != len(coordinates)
                        or row_indices.keys() != coord_set
                    ):
                        raise ValueError(
                            "extracted site set changed at timestep {}".format(time)
                        )
                    order = np.asarray(
                        [row_indices[coordinate] for coordinate in coordinates]
                    )

                frame_grid = ET.SubElement(
                    collection, "Grid", Name="Step_{}".format(time), GridType="Uniform"
                )
                collection_time = time if step_length is None else time * step_length
                ET.SubElement(frame_grid, "Time", Value=str(collection_time))

                topo = ET.SubElement(
                    frame_grid,
                    "Topology",
                    TopologyType="Hexahedron",
                    NumberOfElements=str(n_cells),
                )
                topo_item = ET.SubElement(
                    topo,
                    "DataItem",
                    Dimensions="{} 8".format(n_cells),
                    NumberType="Int",
                    Precision="8",
                    Format="Binary",
                    Endian=endian,
                    Seek=str(conn_seek),
                )
                topo_item.text = mesh_bin.name

                geom = ET.SubElement(frame_grid, "Geometry", GeometryType="XYZ")
                geom_item = ET.SubElement(
                    geom,
                    "DataItem",
                    Dimensions="{} 3".format(n_points),
                    NumberType="Float",
                    Precision="8",
                    Format="Binary",
                    Endian=endian,
                    Seek=str(pts_seek),
                )
                geom_item.text = mesh_bin.name

                for (
                    name,
                    xdr_type,
                    mem_type,
                    length,
                    offset,
                ) in extraction.GetFieldSpec():
                    values = data[name] if order is None else data[name][order]
                    if length == (6,):
                        # HemeLB: XX XY XZ YY YZ ZZ. VTK/XDMF Tensor6: XX YY ZZ XY YZ XZ.
                        values = values[:, [0, 3, 5, 1, 4, 2]]
                    native = np.ascontiguousarray(
                        values, dtype=values.dtype.newbyteorder("=")
                    )
                    # XDMF2/3 readers do not support 64-bit unsigned ints cleanly
                    # across all VTK versions; store uint64 as int64 if representable
                    # or keep native UInt when needed.
                    num_type, precision = _xdmf_number_type(native.dtype)
                    width = native.shape[1] if native.ndim > 1 else 1
                    if width == 1:
                        attr_type = "Scalar"
                        dims = str(n_cells)
                    elif width == 3:
                        attr_type = "Vector"
                        dims = "{} 3".format(n_cells)
                    elif width == 6:
                        attr_type = "Tensor6"
                        dims = "{} 6".format(n_cells)
                    else:
                        attr_type = "Matrix"
                        dims = "{} {}".format(n_cells, width)
                    seek = fields_out.tell()
                    fields_out.write(native.tobytes())
                    attr = ET.SubElement(
                        frame_grid,
                        "Attribute",
                        Name=name,
                        AttributeType=attr_type,
                        Center="Cell",
                    )
                    item = ET.SubElement(
                        attr,
                        "DataItem",
                        Dimensions=dims,
                        NumberType=num_type,
                        Precision=precision,
                        Format="Binary",
                        Endian=endian,
                        Seek=str(seek),
                    )
                    item.text = fields_bin.name

        ET.ElementTree(root).write(xdmf_path, encoding="utf-8", xml_declaration=True)
    except Exception:
        for path in written_files:
            try:
                path.unlink()
            except OSError:
                pass
        raise
    return xdmf_path


def _configure_writer_mode(writer, data_mode):
    if data_mode == "ascii":
        # Avoid appended-data parsing failures seen with VTK 9.1.
        writer.SetDataModeToAscii()
    elif data_mode == "binary":
        writer.SetDataModeToBinary()
    elif data_mode == "appended":
        writer.SetDataModeToAppended()
    else:
        raise ValueError(
            "unsupported data mode {!r}; choose from {}".format(
                data_mode, ", ".join(_DATA_MODES)
            )
        )


def export(
    input_file,
    output_prefix=None,
    step_length=None,
    *,
    data_mode="ascii",
    overwrite=False,
    timesteps=None,
    zero_pad=False,
):
    """Write VTU files and return the PVD path. Existing outputs are refused unless overwrite=True.

    Collection times are lattice timesteps unless step_length (seconds) is given.
    Six-component fields follow HemeLB's symmetric tensor convention.
    """
    source = Path(input_file)
    if not source.is_file():
        raise ValueError("extraction file does not exist: " + str(source))
    if step_length is not None and (not math.isfinite(step_length) or step_length <= 0):
        raise ValueError("step length must be finite and positive")
    if data_mode not in _DATA_MODES:
        raise ValueError(
            "unsupported data mode {!r}; choose from {}".format(
                data_mode, ", ".join(_DATA_MODES)
            )
        )
    extraction = ExtractedProperty(str(source))
    if extraction.siteCount == 0 or len(extraction.times) == 0:
        raise ValueError("extraction has no sites or saved timesteps")
    if not math.isfinite(extraction.voxelSizeMetres) or extraction.voxelSizeMetres <= 0:
        raise ValueError("extraction voxel size must be finite and positive")
    if not np.all(np.isfinite(extraction.originMetres)):
        raise ValueError("extraction origin must be finite")
    all_times = [int(time) for time in extraction.times]
    if len(set(all_times)) != len(all_times):
        raise ValueError("extraction has duplicate timesteps")

    if timesteps is not None:
        requested = [int(t) for t in timesteps]
        if not requested:
            raise ValueError("timesteps selection must not be empty")
        available = {t: idx for idx, t in enumerate(all_times)}
        missing = [t for t in requested if t not in available]
        if missing:
            raise ValueError(
                "requested timestep(s) not found in extraction: "
                + ", ".join(str(t) for t in missing)
            )
        selected = [(available[t], t) for t in dict.fromkeys(requested)]
    else:
        selected = list(enumerate(all_times))

    prefix = (
        Path(output_prefix) if output_prefix is not None else source.with_suffix("")
    )
    if prefix.suffix.lower() in (".pvd", ".xdmf"):
        prefix = prefix.with_suffix("")
    if data_mode == "xdmf":
        return _export_xdmf(extraction, selected, prefix, step_length, overwrite)
    pvd = prefix.parent / (prefix.name + ".pvd")
    pad_width = len(str(max(t for _, t in selected))) if zero_pad else 0
    files = [
        prefix.parent
        / (
            "{}_{:0{width}d}.vtu".format(prefix.name, time, width=pad_width)
            if zero_pad
            else "{}_{}.vtu".format(prefix.name, time)
        )
        for _, time in selected
    ]
    if not overwrite:
        for path in [pvd] + files:
            if path.exists():
                raise ValueError("output already exists: " + str(path))

    first_index = selected[0][0]
    first = extraction.GetByIndex(first_index)
    first_grid = np.asarray(first.grid, dtype=np.int64)
    if len(np.unique(first_grid, axis=0)) != len(first_grid):
        raise ValueError("extraction contains duplicate grid coordinates")
    grid = _voxel_grid(first_grid, extraction.voxelSizeMetres, extraction.originMetres)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    writer = vtk.vtkXMLUnstructuredGridWriter()
    writer.SetInputData(grid)
    _configure_writer_mode(writer, data_mode)

    collection = ET.Element("VTKFile", type="Collection", version="0.1")
    datasets = ET.SubElement(collection, "Collection")
    coordinates = None
    written_files = []
    try:
        for frame_idx, ((src_index, time), path) in enumerate(zip(selected, files)):
            data = first if frame_idx == 0 else extraction.GetByIndex(src_index)
            if frame_idx == 0 or np.array_equal(data.grid, first_grid):
                order = None
            else:
                if coordinates is None:
                    coordinates = [tuple(int(c) for c in row) for row in first_grid]
                    coord_set = set(coordinates)
                row_indices = {
                    tuple(int(c) for c in row): i for i, row in enumerate(data.grid)
                }
                if (
                    len(row_indices) != len(coordinates)
                    or row_indices.keys() != coord_set
                ):
                    raise ValueError(
                        "extracted site set changed at timestep {}".format(time)
                    )
                order = np.asarray(
                    [row_indices[coordinate] for coordinate in coordinates]
                )
            grid.GetCellData().Initialize()
            for name, xdr_type, mem_type, length, offset in extraction.GetFieldSpec():
                values = data[name] if order is None else data[name][order]
                if length == (6,):
                    # HemeLB: XX XY XZ YY YZ ZZ. VTK: XX YY ZZ XY YZ XZ.
                    values = values[:, [0, 3, 5, 1, 4, 2]]
                native = np.ascontiguousarray(
                    values, dtype=values.dtype.newbyteorder("=")
                )
                array = numpy_to_vtk(native, deep=True)
                array.SetName(name)
                grid.GetCellData().AddArray(array)
            grid.Modified()
            writer.SetFileName(str(path))
            if writer.Write() != 1 or writer.GetErrorCode() != 0:
                raise RuntimeError("could not write " + str(path))
            written_files.append(path)
            collection_time = time if step_length is None else time * step_length
            ET.SubElement(
                datasets,
                "DataSet",
                timestep=str(collection_time),
                group="",
                part="0",
                file=path.name,
            )
        ET.ElementTree(collection).write(pvd, encoding="utf-8", xml_declaration=True)
    except Exception:
        for path in written_files:
            try:
                path.unlink()
            except OSError:
                pass
        raise
    return pvd


def _parse_timesteps_arg(values):
    if not values:
        return None
    result = []
    for item in values:
        for part in item.split(","):
            part = part.strip()
            if not part:
                raise argparse.ArgumentTypeError("empty timestep in --timesteps")
            try:
                result.append(int(part))
            except ValueError:
                raise argparse.ArgumentTypeError(
                    "invalid timestep value: {!r}".format(part)
                ) from None
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="hlb-extracted-to-vtk",
        description="Export a HemeLB extraction (.xtr) to VTU files and a "
        "ParaView PVD collection. Positions are metres; fields are cell data. "
        "No GMY or XML is required.",
    )
    parser.add_argument("input", help="extraction file (.xtr)")
    parser.add_argument(
        "output", nargs="?", help="output prefix or .pvd path (default: input basename)"
    )
    parser.add_argument(
        "--step-length",
        type=float,
        help="seconds per lattice timestep; omit to use lattice timesteps in the PVD",
    )
    parser.add_argument(
        "--format",
        dest="data_mode",
        choices=_DATA_MODES,
        default="ascii",
        help="output format: ascii/binary/appended VTU+PVD (default: ascii for "
        "broad VTK compatibility), or xdmf (writes static mesh once + binary fields)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="overwrite existing VTU or PVD output files",
    )
    parser.add_argument(
        "--timesteps",
        action="append",
        metavar="T[,T...]",
        help="export only these lattice timesteps (comma-separated or repeated)",
    )
    parser.add_argument(
        "--zero-pad",
        action="store_true",
        help="zero-pad timestep numbers in VTU filenames",
    )
    args = parser.parse_args(argv)
    timesteps = None
    if args.timesteps is not None:
        try:
            timesteps = _parse_timesteps_arg(args.timesteps)
        except argparse.ArgumentTypeError as error:
            parser.error(str(error))
    try:
        output = export(
            args.input,
            args.output,
            args.step_length,
            data_mode=args.data_mode,
            overwrite=args.overwrite,
            timesteps=timesteps,
            zero_pad=args.zero_pad,
        )
    except (OSError, ValueError, AssertionError, RuntimeError) as error:
        parser.exit(1, "{}: error: {}\n".format(parser.prog, error))
    print("Wrote {}; open this collection in ParaView".format(output))


if __name__ == "__main__":
    main()
