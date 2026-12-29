# Read and convert HemeLB files

The `hlb` Python package reads simulation outputs (`.xtr`) and converts them
to CSV, ParaView VTU/XDMF, or STL previews. The [install script](install.md)
installs it into the `gmy-tool` conda environment:

```sh
conda activate gmy-tool
hlb-dump-extracted-properties --help
```

The reader accepts extraction versions 4 and 5 (this branch writes version 5,
with velocity in `m/s` and pressure in `mmHg`; see
[Extraction format](../dev/file-formats/extraction.md)).

## Export to CSV

```sh
hlb-dump-extracted-properties results/Extracted/whole.xtr whole.csv
```

- Omit the output path to print to standard output.
- Default output separates timesteps with `#` comment headers and splits
  vector fields into component columns.
- Pass `--tidy` for a flat CSV with a header row and a leading `timestep`
  column (ready for pandas, R, or spreadsheets).
- Pass `--timesteps 100,200` to export only selected timesteps.

## Export for ParaView

Export `.xtr` files for ParaView (**ParaView 5.13.3 GUI tested**):

```sh
hlb-extracted-to-vtk results/Extracted/whole.xtr whole --step-length 0.0001
```

Open `whole.pvd` in ParaView, click **Apply**, and select `pressure` or
`velocity` (**Magnitude**) under cell data.

| Flag | Purpose |
| :--- | :--- |
| `--format ascii` *(default)* | ASCII `.vtu` frames + `.pvd` collection (broadest compatibility) |
| `--format binary` | Inline binary `.vtu` frames (~7× smaller than ASCII) |
| `--format appended` | Appended binary `.vtu` frames |
| `--format xdmf` | Static-mesh XDMF: writes the voxel mesh once (`<stem>_mesh.bin`) + binary cell fields (`<stem>_fields.bin`) + `<stem>.xdmf` for large multi-timestep runs |
| `--timesteps T[,T...]` | Export only selected timesteps (repeatable or comma-separated) |
| `--zero-pad` | Zero-pad frame filenames for lexicographical sorting |
| `--overwrite` | Replace existing outputs (refused by default; partial frames are cleaned up on error) |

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

> [!TIP]
> Row order and synthetic `id` values depend on MPI decomposition. When
> comparing results across runs or different rank counts, always match sites by
> their integer `grid` coordinates.

## Geometry utilities

Every command supports `-h` / `--help`:

| Command | Purpose |
| :--- | :--- |
| `hlb-gmy-countsites mesh.gmy` | Print the total fluid-site count |
| `hlb-gmy-selfconsistent mesh.gmy` | Check internal block and site consistency |
| `hlb-gmy-to-stl input.xml preview.stl` | Export voxelised fluid faces as binary STL (`--scale`, `--overwrite`) |
| `hlb-gmy-decompress` | Decompress a `.gmy` file |
| `hlb-gmy-compress` | Re-compress an uncompressed `.gmy` representation |
| `hlb-gmy-3to4 config.xml` | Convert legacy format-3 geometry + XML into `converted/` |

`Scripts/gmy-to-stl.py` delegates to `hlb-gmy-to-stl`.

## Install `python-tools` standalone

Requires a C compiler, NumPy, Cython, and VTK Python bindings (tested on
Python 3.8 through 3.13):

```sh
python -m venv "$HOME/.venvs/hemelb-tools"
. "$HOME/.venvs/hemelb-tools/bin/activate"
python -m pip install ./python-tools
```

> [!WARNING]
> Always run `hlb-*` commands (and `python -c "import hlb..."`) from **outside**
> the `python-tools/` source folder. Running inside `python-tools/` shadows the
> installed package with the uncompiled source directory and causes missing
> Cython-extension import errors.

If you also need the geometry tool, use the
[locked conda environment](geometry-tool.md#installing-the-geometry-tool-manually).

## Next steps

- Run the Python test suite via [Developer guide — How to run the tests](../dev/README.md#how-to-run-the-tests).
- Read the ParaView validation notes in [ParaView validation](../dev/paraview-validation.md).
