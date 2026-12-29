# Read and convert HemeLB files

The `hlb` Python package provides extraction readers, ParaView/CSV exporters,
and geometry utilities. The [install script](install.md) installs it into the
`gmy-tool` conda environment:

```sh
conda activate gmy-tool
hlb-dump-extracted-properties --help
```

> [!NOTE]
> The solver on `fix/hemelb-improvements` writes **extraction version 5** with
> velocity in `m/s` and pressure in `mmHg`. The `hlb` reader accepts versions
> **4 and 5** (not version 6/7). See [Extraction format](../dev/file-formats/extraction.md)
> for binary details.

## Install `python-tools` standalone

Requires a C compiler, NumPy, Cython, and VTK Python bindings (tested in CI on
Python 3.8 through 3.13):

```sh
python -m venv "$HOME/.venvs/hemelb-tools"
. "$HOME/.venvs/hemelb-tools/bin/activate"
python -m pip install ./python-tools
```

If you also need the geometry tool, use the
[locked conda environment](geometry-tool.md#installing-the-geometry-tool-manually).
Always run `hlb-*` commands from outside `python-tools/` so Python loads the
installed compiled extensions.

## Export to CSV

```sh
hlb-dump-extracted-properties results/Extracted/whole.xtr whole.csv
```

- Omit the output path to write to standard output.
- Default output writes `#` comment headers per timestep and splits vector
  fields into component columns (keep comment headers to separate timesteps).
- Pass `--tidy` for a standard CSV table with a header row and a leading
  `timestep` column (ideal for pandas, R, or spreadsheets).
- Pass `--timesteps 100,200` (comma-separated or repeated) to export a subset
  of saved timesteps.

## Read fields in Python

```python
from hlb.parsers.extraction import ExtractedProperty

extraction = ExtractedProperty("results/Extracted/whole.xtr")
print(extraction.times)

fields = extraction.GetByIndex(0)  # or extraction.GetByTimeStep(100)
print(fields.grid)       # Integer lattice coordinates (N, 3)
print(fields.position)   # Physical positions in metres (N, 3)
print(fields.velocity)   # m/s (when requested in XML)
print(fields.pressure)   # mmHg (pressure offset restored from header)
```

Field attributes match the XML `<field name="...">` (defaulting to `type`).
Row order and synthetic `id` values depend on MPI decomposition—always match
sites across runs or rank counts by `grid` coordinates.

## Export for ParaView

Export `.xtr` outputs into ParaView-ready files (**ParaView 5.13.3 GUI tested**):

```sh
hlb-extracted-to-vtk results/Extracted/whole.xtr whole --step-length 0.0001
```

Open `whole.pvd` in ParaView, click **Apply**, select `pressure` or `velocity`
(**Magnitude**) under cell data, and step through frames with the time
controls.

| Flag | Purpose |
| :--- | :--- |
| `--format ascii` *(default)* | ASCII `.vtu` frames + `.pvd` collection (broadest compatibility) |
| `--format binary` | Inline binary `.vtu` frames (~7× smaller than ASCII; avoids VTK 9.1 appended-data issues) |
| `--format appended` | Appended binary `.vtu` frames |
| `--format xdmf` | Static-mesh XDMF: writes voxel geometry once (`<stem>_mesh.bin`) + binary cell fields (`<stem>_fields.bin`) + `<stem>.xdmf` for large multi-timestep runs |
| `--timesteps T[,T...]` | Export only selected timesteps (repeatable or comma-separated) |
| `--zero-pad` | Zero-pad frame filenames for clean lexicographical sorting |
| `--overwrite` | Replace existing output files (refused by default; partial frames are cleaned up on error) |

## Geometry utilities

Every command supports `-h` / `--help`:

| Command | Purpose |
| :--- | :--- |
| `hlb-gmy-countsites mesh.gmy` | Print the total fluid-site count |
| `hlb-gmy-selfconsistent mesh.gmy` | Verify internal block and site consistency |
| `hlb-gmy-to-stl input.xml preview.stl` | Export voxelised fluid boundary faces as binary STL (`--scale`, `--overwrite`) |
| `hlb-gmy-decompress` | Decompress a `.gmy` file |
| `hlb-gmy-compress` | Re-compress an uncompressed `.gmy` representation |
| `hlb-gmy-3to4 config.xml` | Convert legacy format-3 geometry + XML into `converted/` |

`Scripts/gmy-to-stl.py` delegates to `hlb-gmy-to-stl` and produces a stepped
surface preview when the original STL is unavailable. `hlb-gmy-3to4` applies
only to legacy geometry format 3 (see [Geometry format](../dev/file-formats/geometry.md)
and [Old geometry format](../dev/file-formats/old-geometry.md)).

## Next steps

- Run the Python test suite via [Developer guide — How to run the tests](../dev/README.md#how-to-run-the-tests).
- Inspect the ParaView validation notes in [ParaView validation](../dev/paraview-validation.md).
