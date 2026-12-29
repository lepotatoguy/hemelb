# This file is part of HemeLB and is Copyright (C)
# the HemeLB team and/or their institutions, as detailed in the
# file AUTHORS. This software is provided under the terms of the
# license in the file LICENSE.
import argparse
import math
import os
import sys

import numpy as np

from ..parsers.extraction import ExtractedProperty

_ROW_CHUNK_SIZE = 50000


def _columns(field_spec):
    columns = []
    for name, xdrType, memType, length, offset in field_spec:
        width = math.prod(length) if isinstance(length, tuple) and length else 1
        if width == 1:
            columns.append(name)
        else:
            columns.extend("{}_{}".format(name, index) for index in range(width))
    return columns


def _select_timesteps(propFile, timesteps):
    if timesteps is None:
        return list(propFile.times)
    requested = [int(t) for t in timesteps]
    if not requested:
        raise ValueError("timesteps selection must not be empty")
    available = {int(t) for t in propFile.times}
    missing = [t for t in requested if t not in available]
    if missing:
        raise ValueError(
            "requested timestep(s) not found in extraction: "
            + ", ".join(str(t) for t in missing)
        )
    return list(dict.fromkeys(requested))


def _write_dump(filename, stream, timesteps=None, tidy=False):
    propFile = ExtractedProperty(filename)
    selected_times = _select_timesteps(propFile, timesteps)

    if tidy:
        header_cols = ["timestep"] + _columns(propFile._fieldSpec)
        print(",".join(header_cols), file=stream)
        for t in selected_times:
            fields = propFile.GetByTimeStep(t)
            _write_rows(fields, propFile._fieldSpec, stream, prefix_column=str(int(t)))
        return

    print('# Dump of file "{}"'.format(filename), file=stream)
    print("# File has {} sites.".format(propFile.siteCount), file=stream)
    print("# File has {} fields:".format(propFile.fieldCount), file=stream)
    for name, xdrType, memType, length, offset in propFile._fieldSpec:
        print('#     "{0}", length {1}'.format(name, length), file=stream)
    print("# Geometry origin = {} m".format(propFile.originMetres), file=stream)
    print("# Voxel size = {} m".format(propFile.voxelSizeMetres), file=stream)

    header = "# " + ", ".join(_columns(propFile._fieldSpec))
    print(header, file=stream)
    for t in selected_times:
        fields = propFile.GetByTimeStep(t)
        print("# Timestep {:d}".format(t), file=stream)
        _write_rows(fields, propFile._fieldSpec, stream)
        print("", file=stream)


def _write_rows(
    fields, field_spec, stream, prefix_column=None, chunk_size=_ROW_CHUNK_SIZE
):
    """Write one comma-separated line per site in bounded-memory chunks.

    Each column is converted to text with NumPy in one step instead of one
    value at a time; astype(str) gives the same text as str() on each value,
    so the output is unchanged (tests/test_dumpextracted.py checks this).
    """
    n_rows = len(fields)
    if n_rows == 0 or not field_spec:
        return
    for start in range(0, n_rows, chunk_size):
        stop = min(start + chunk_size, n_rows)
        chunk = fields[start:stop]
        columns = []
        if prefix_column is not None:
            columns.append([prefix_column] * (stop - start))
        for name, xdrType, memType, length, offset in field_spec:
            values = np.asarray(chunk[name])
            values = values.reshape(values.shape[0], -1)
            columns.extend(values[:, i].astype(str) for i in range(values.shape[1]))
        stream.write("\n".join(map(",".join, zip(*columns))))
        stream.write("\n")


def unpack(filename, stream=sys.stdout, out_csv=None, *, timesteps=None, tidy=False):
    """Dump an extraction file to a text stream or output file.

    ``stream`` is retained for API compatibility.  ``out_csv`` is a
    convenient file-path form for command-line callers.
    """
    if out_csv is not None:
        with open(os.fspath(out_csv), "w", newline="") as output:
            _write_dump(filename, output, timesteps=timesteps, tidy=tidy)
        return
    _write_dump(filename, stream, timesteps=timesteps, tidy=tidy)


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


def main(argv=None, stream=sys.stdout):
    parser = argparse.ArgumentParser(
        prog="hlb-dump-extracted-properties",
        description="Write a HemeLB extraction file (.xtr) as text: a commented "
        "header, then one comma-separated line per site and timestep. Vector "
        "fields are split into one column per component.",
    )
    parser.add_argument("input", help="extraction file (.xtr) written by HemeLB")
    parser.add_argument(
        "output",
        nargs="?",
        help="file to write; if omitted, the text is printed (redirect with > file.csv)",
    )
    parser.add_argument(
        "--timesteps",
        action="append",
        metavar="T[,T...]",
        help="export only these lattice timesteps (comma-separated or repeated)",
    )
    parser.add_argument(
        "--tidy",
        action="store_true",
        help="write standard CSV with a header row and a leading timestep column "
        "(no comment lines or blank separators)",
    )
    args = parser.parse_args(argv)
    if not os.path.isfile(args.input):
        parser.error("extraction file %r does not exist" % args.input)
    extra = {}
    if args.timesteps is not None:
        try:
            extra["timesteps"] = _parse_timesteps_arg(args.timesteps)
        except argparse.ArgumentTypeError as error:
            parser.error(str(error))
    if args.tidy:
        extra["tidy"] = True
    try:
        if args.output is None:
            unpack(args.input, stream=stream, **extra)
        else:
            unpack(args.input, out_csv=args.output, **extra)
    except ValueError as error:
        parser.error(str(error))
