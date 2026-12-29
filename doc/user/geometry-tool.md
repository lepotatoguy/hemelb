<!-- This file is part of HemeLB and is Copyright (C) -->
<!-- the HemeLB team and/or their institutions, as detailed in the -->
<!-- file AUTHORS. This software is provided under the terms of the -->
<!-- license in the file LICENSE. -->

# HemeLB geometry generation tool

The geometry tool converts a vessel STL surface into the two inputs HemeLB
requires: a voxelised lattice file (`.gmy`) and a version 5 configuration file
(`.xml`). It ships with a graphical editor (`hlb-gmy-gui`) for placing inlets,
outlets, and the seed point interactively, and a command-line generator
(`hlb-gmy-cli`) for reproducible and scripted runs from a `.pr2` profile.
*(Older files refer to this tool as the "setuptool".)*

**Contents:** [Install](#install) · [Test](#test) · [Run GUI](#run-gui) · [Closed or open STL surfaces](#preparing-the-surface-closed-or-open) · [Command-line generator](#run-the-command-line-generator) · [Regenerate from STL](#regenerate-the-case-from-stl-optional) · [Profile format (`.pr2`)](#profile-pr2-files)

## Install

The recommended setup uses [the install script](install.md), which installs
both the geometry tool and Python tools into a locked `gmy-tool` conda
environment:

```sh
Scripts/install_hemelb.sh
conda activate gmy-tool
hlb-gmy-cli --help
```

### Installing the geometry tool manually

The repository pins a complete conda environment in
`geometry-tool/conda-lock/` (and lists main package versions in
`geometry-tool/conda-environment.yml` and [INSTALL](../../INSTALL)). You also
need a C++20 compiler (Xcode Command Line Tools on macOS, `build-essential` on
Ubuntu).

> [!NOTE]
> **VMTK is optional.** When VMTK 1.5 is installed (as in the locked Python
> 3.8–3.11 conda environments for `linux-64` and `osx-64`), the tool uses VMTK
> for surface capping. When VMTK is absent (for example on Python 3.12/3.13 or
> native Apple Silicon environments), `OutputGeneration` automatically falls
> back to a pure-VTK boundary-loop capper.

Run from the repository root and choose the matching platform lock. On Apple
Silicon, install Rosetta 2 first if absent and create the `osx-64` environment:

```sh
# macOS (Intel or Apple Silicon via Rosetta 2)
CONDA_SUBDIR=osx-64 conda create -n gmy-tool --file geometry-tool/conda-lock/osx-64.txt
conda activate gmy-tool
conda config --env --set subdir osx-64
```

On Linux `x86_64`:

```sh
conda create -n gmy-tool --file geometry-tool/conda-lock/linux-64.txt
conda activate gmy-tool
```

Install both packages against the locked environment dependencies:

```sh
export CMAKE_PREFIX_PATH="$CONDA_PREFIX"
python -m pip install --no-deps --no-build-isolation ./python-tools
python -m pip install --no-deps --no-build-isolation ./geometry-tool
```

- `--no-deps` prevents `pip` from upgrading or replacing locked conda packages.
- `--no-build-isolation` builds against the environment's NumPy, Cython, and
  pybind11 (an isolated build uses `geometry-tool/pyproject.toml`).
- CMake searches `$CONDA_PREFIX` first for CGAL 5, Boost, and VTK, and applies
  the CGAL 5.6 Clang header workaround to a build-local copy only.

**macOS GUI launcher.** macOS requires a framework Python build to open GUI
windows (otherwise `hlb-gmy-gui` exits with `"This program needs access to the
screen"`). Configure the launcher once after installing:

```sh
# python.app is already included in geometry-tool/conda-lock/osx-64.txt
python geometry-tool/macos-fix-gui-launcher.py
```

**Without conda.** The [geometry-tool CI workflow](../../.github/workflows/gmy-tool.yml)
shows a non-conda setup using [hemelb-codes/vmtk-build](https://github.com/hemelb-codes/vmtk-build).
On Apple Silicon, never mix an Intel `osx-64` geometry environment with a
native `arm64` solver build.

## Test

Activate `gmy-tool` and run `pytest` **from `geometry-tool/tests/`** (running
from `geometry-tool/` would shadow the installed compiled extension with the
source tree):

```sh
cd geometry-tool/tests
pytest
```

GUI tests skip when wxPython is absent, and layout tests require a display. On
macOS, run them with the framework interpreter:

```sh
"$CONDA_PREFIX/python.app/Contents/MacOS/python" -m pytest
```

See [Developer guide — How to run the tests](../dev/README.md#how-to-run-the-tests)
for all suites.

## Run GUI

Activate the environment and launch `hlb-gmy-gui` (pass `--help` for all
flags):

```sh
hlb-gmy-gui --profile vessel.pr2
```

| Option | Purpose |
| :--- | :--- |
| `--profile PATH` | Open an existing `.pr2` or legacy `.pro` profile |
| `--stl PATH` | Pre-select the input STL surface |
| `--geometry PATH` | Set the output `.gmy` path |
| `--xml PATH` | Set the output `.xml` path |

The tools panel scrolls automatically on small windows, keeping focused
controls in view. Use **Fit** to frame the mesh and **X**, **Y**, or **Z** for
axis-aligned views.

### Typical GUI workflow

1. **Choose** an STL file (or **Open Profile** for `.pr2`/`.pro`) and select
   its units (`m`, `mm`, or `µm`). Voxel size defaults to the mesh's average
   edge length; edit it or click **Reset**.
2. **Add Inlet** / **Add Outlet**, then **Place** each iolet on the surface
   and adjust its centre, inward normal (pointing into the fluid), and radius.
   Select a **Boundary Condition** preset:
   - `pressure_cosine`: `x` mean (`mmHg`), `y` amplitude (`mmHg`), `z` phase (`rad`).
   - `velocity_parabolic`: peak velocity (`MaxSpeed`, `m/s`).
   - `velocity_womersley`: pressure-gradient amplitude (`mmHg/m`) and Womersley number.
3. Adjust simulation timing in the **Timing** panel (`TimeStepSeconds`,
   `DurationSeconds`, `PulsePeriodSeconds`).
4. Click **Place** for the seed point, pick a surface reference, click
   **Finish**, and adjust coordinates so the seed lies **strictly inside** the
   fluid volume (for the bundled cylinder: `(0, 0, 0)` in `mm`).
5. Set output `.gmy` and `.xml` paths and click **Generate**. Validation
   errors and geometry warnings appear in a message box.
6. Click **Save Profile** to store a `.pr2` file for scripted runs with
   `hlb-gmy-cli`.

> [!NOTE]
> The **DEBUG** button (Python debugger) appears only when `hlb-gmy-gui` is
> launched from a terminal. The preview remains empty until an STL loads; do
> not ignore VTK reader errors if loading fails.

## Preparing the surface: closed or open

Both **closed** (end-capped) and **open** (pipe-ended) STL surfaces produce
identical geometries because the generator caps openings automatically:

1. Every hole in the surface is sealed with a flat triangulated **wall** cap.
2. Each inlet/outlet clips the surface behind its plane within its radius and
   caps that opening with the iolet ID.
3. The surface component closest to the seed point is kept and voxelised.

Verified on a `10 mm` long, `1 mm` radius tube (`1.5 mm` iolet radius, `0.1 mm`
voxel size):

| Iolet placement | Closed tube | Open tube |
| :--- | :--- | :--- |
| Inside vessel (`0.5 mm` from each end) | 30,968 fluid sites, 316 inlet, 316 outlet | Identical |
| Exactly at vessel ends | 31,600 fluid sites, 316 inlet, 316 outlet | Identical |
| `0.5 mm` beyond vessel ends | 31,600 fluid sites, **0 inlet / 0 outlet** | Identical |

Practical rules:

- **Place an iolet on every flow opening.** Any open end without an iolet is
  capped as a solid wall silently.
- **Place iolets at or slightly inside the ends** with normals pointing into
  the fluid. Slightly inset iolets cut cleanly past irregular end caps; iolets
  outside the vessel trigger a `"lies outside the vessel"` warning.
- **Size iolet radii comfortably larger than the local vessel radius.** An
  iolet that misses the wall warns `"does not reach the surface"`, and one
  barely reaching the wall (`> 0.9 × radius`) warns `"only just reaches the
  surface"`.
- **Inspect unintended wall holes:** holes in the vessel wall are also capped
  as wall.

## Run the command-line generator

`hlb-gmy-cli` runs the same validation and generation pipeline as the GUI's
**Generate** button, headless:

```sh
hlb-gmy-cli example.pr2
```

Keep the STL beside the profile when `StlFile` is a relative filename. Any
profile field can be overridden for a single run without modifying the `.pr2`
file (`hlb-gmy-cli --help` shows all options):

```text
hlb-gmy-cli PROFILE [--stl PATH] [--stl-units {m,mm,um}] [--seed X Y Z]
                    [--voxel METRES] [--timestep SECONDS] [--period SECONDS]
                    [--duration SECONDS]
                    [--inlet-condition {pressure_cosine,velocity_parabolic,velocity_womersley}]
                    [--inlet-max-speed M_PER_S] [--inlet-pgrad-amp MMHG_PER_M]
                    [--inlet-womersley ALPHA]
                    [--geometry PATH] [--xml PATH]
```

### Generation pipeline

1. **Load profile** (`.pr2` YAML or legacy `.pro`), resolving relative paths
   from the profile's directory.
2. **Apply CLI overrides** without editing the source profile.
3. **Validate inputs:** checks STL readability, positive voxel size and
   timing, valid seed point, valid iolet presets, non-zero normals, and
   existing output directories (exiting with status `2` on error).
4. **Clip and cap** each inlet/outlet and keep the surface component closest
   to the seed point.
5. **Voxelise** into `8×8×8` site blocks with at least one solid padding site
   around every side.
6. **Warn on silent geometry traps** (iolet outside vessel, iolet not/barely
   reaching wall, seed outside capped surface) without aborting generation.
7. **Write `.gmy` atomically** (via temporary file + rename) and write `.xml`.

### CLI options

| Option | Profile field | Meaning |
| :--- | :--- | :--- |
| `PROFILE` | — | Input `.pr2` or `.pro` profile |
| `--stl PATH` | `StlFile` | Override surface mesh (resets voxel size to mean edge length unless `--voxel` is given) |
| `--stl-units {m,mm,um}` | `StlFileUnitId` (`0`, `1`, `2`) | Units for STL, seed point, iolet centres, and iolet radii |
| `--seed X Y Z` | `SeedPoint` | Interior fluid point in STL units |
| `--voxel METRES` | `VoxelSize` | Lattice spacing in **metres** (halving multiplies site count by ~8×) |
| `--timestep SECONDS` | `TimeStepSeconds` | Time step written to XML (not auto-scaled when `--voxel` changes) |
| `--period SECONDS` | `PulsePeriodSeconds` | Cosine pressure / Womersley period for all iolets (default `1 s`) |
| `--duration SECONDS` | `DurationSeconds` | Total time; XML `steps = round(duration / timestep)` |
| `--inlet-condition TYPE` | `ConditionType` | Override all inlets: `pressure_cosine`, `velocity_parabolic`, or `velocity_womersley` |
| `--inlet-max-speed V` | `MaxSpeed` | Peak speed (`m/s`) for `velocity_parabolic` inlets |
| `--inlet-pgrad-amp A` | `PressureGradientAmplitude` | Pressure gradient amplitude (`mmHg/m`) for `velocity_womersley` inlets |
| `--inlet-womersley W` | `WomersleyNumber` | Dimensionless Womersley number for `velocity_womersley` inlets |
| `--geometry PATH` | `OutputGeometryFile` | Output `.gmy` path (relative to current working directory) |
| `--xml PATH` | `OutputXmlFile` | Output `.xml` path (relative to current working directory; links `.gmy` relatively) |

### What the generated XML contains

| XML element | Source |
| :--- | :--- |
| `simulation/step_length`, `steps` | `TimeStepSeconds`, `round(DurationSeconds / TimeStepSeconds)` |
| `simulation/voxel_size`, `origin` | Voxel size and computed domain origin (`m`) |
| `simulation/stresstype` | `1` |
| `geometry/datafile` | Relative path from the `.xml` to the `.gmy` |
| `inlets/inlet`, `outlets/outlet` | Cosine pressure (default), parabolic velocity, or Womersley velocity per iolet preset, plus `normal` and `position` (`m`) |
| `visualisation` | Fixed defaults |
| `initialconditions` | Uniform pressure `0 mmHg` |

> [!TIP]
> Generated XML contains no `<properties>` section, so HemeLB writes no field
> files until you add one (see [XML configuration](XmlConfiguration.md#extracted-properties)).
> If you use velocity inlets, make sure your HemeLB executable was compiled
> with `-DHEMELB_INLET_BOUNDARY=LADDIOLET`.

### Verify the generated files

```sh
hlb-gmy-countsites output.gmy
hlb-gmy-selfconsistent output.gmy
hemelb-confcheck --check-geometry output.xml
mpirun -n 4 hemelb -in output.xml -out results
```

### Things to watch

- **Seed outside capped surface:** triggers a warning; simple tubes may still
  succeed, but branched vessels can select the wrong component.
- **Iolet position & radius:** ensure every iolet cuts cleanly across the full
  cross-section (especially on non-circular vessels, where the nearest-wall
  check only inspects the closest point).
- **Units mismatch on `--voxel`:** `--voxel` is always in **metres**. Reading
  a millimetre STL as metres (`--stl-units m`) inflates the grid 1,000× and
  fails with `"Geometry header is too large for the file writer"`.
- **Time step & stability:** changing voxel size does not adjust
  `TimeStepSeconds`; verify `tau` with `hemelb-confcheck`.
- **Existing output directories:** output folders must exist before running.

### Legacy `.pro` profiles

Convert an older `.pro` pickle profile to YAML `.pr2`:

```sh
hlb-pro2pr2 old-profile.pro new-profile.pr2
```

Omitting the output path writes `<input>.pr2` alongside the source file. You
can also run `python -m HlbGmyTool.scripts.pro_to_pr2` (or `hlb-config2gmy
INPUT OUTPUT` for legacy scripts).

- `.pro` files are read through a restricted unpickler that only allows known
  `HemeLbSetupTool` classes—arbitrary code execution is blocked.
- Legacy `Steps`/`Cycles` timing fields convert assuming 70 bpm (`period =
  60/70 s`) and cannot be mixed with `TimeStepSeconds`/`DurationSeconds`.
- Example converted profile:
  `Code/tests/pythontests/resources/poiseuille_flow_test.pr2`.

## Regenerate the case from STL (optional)

Inside your copied [quick-start](getting-started.md) folder (`gmy-tool`
active):

```sh
hlb-gmy-cli first-run.pr2
hlb-gmy-countsites first-run.gmy
hlb-gmy-selfconsistent first-run.gmy
```

This regenerates `first-run.gmy` and writes `generated.xml`. Copy the
`<properties>` block from `first-run.xml` into `generated.xml` to enable field
and checkpoint output:

```sh
python - <<'PYCODE'
import copy
import xml.etree.ElementTree as ET

tree = ET.parse("generated.xml")
outputs = ET.parse("first-run.xml").getroot().find("properties")
tree.getroot().append(copy.deepcopy(outputs))
tree.write("generated.xml", encoding="utf-8", xml_declaration=True)
PYCODE
```

Validate, run, and export:

```sh
hemelb-confcheck --check-geometry generated.xml
mpirun -n 2 hemelb -in generated.xml -out generated-results
hlb-dump-extracted-properties generated-results/Extracted/whole.xtr generated-whole.csv
```

Always pair `generated.xml` with the regenerated `first-run.gmy` (and
regenerate before re-appending `<properties>` so the block is not duplicated).

## Profile (`.pr2`) files

Profiles are human-editable YAML files. Floats default to hexadecimal
(`float.hex()`) for exact round-trips, but standard integers (`3`), decimals
(`0.5`, `1.0e-5`), and unquoted exponents (`1e-5`) are all accepted. Relative
paths resolve from the `.pr2` file's directory.

| Field | Meaning |
| :--- | :--- |
| `StlFile` | Input STL path |
| `StlFileUnitId` | STL coordinate units: `0` = `m`, `1` = `mm`, `2` = `µm` |
| `VoxelSize` | Lattice spacing in STL units |
| `SeedPoint` (`x`, `y`, `z`) | Interior fluid seed point in STL units |
| `Iolets` | List of `Inlet`/`Outlet` entries with `Name`, `Centre`, `Normal` (inward), `Radius` (STL units), `Pressure` (`x` mean `mmHg`, `y` amplitude `mmHg`, `z` phase `rad`), and optional `ConditionType` (`pressure_cosine`, `velocity_parabolic` with `MaxSpeed`, or `velocity_womersley` with `PressureGradientAmplitude` and `WomersleyNumber`) |
| `TimeStepSeconds`, `DurationSeconds` | Time step and total duration in seconds |
| `PulsePeriodSeconds` | Optional period in seconds for cosine pressure / Womersley velocity (default `1 s`) |
| `OutputGeometryFile`, `OutputXmlFile` | Output paths relative to the profile |

## Next steps

- Configure field outputs and boundary options in [XML configuration](XmlConfiguration.md).
- Diagnose import or build errors in [Troubleshooting](troubleshooting.md).
