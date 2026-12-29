# Troubleshooting

These checks apply to `fix/hemelb-improvements` (**XML v5**, **pressure in
mmHg**, **TinyXML 2.x**, **extraction/checkpoint v5**). For a clean baseline,
try the [quick-start cylinder example](getting-started.md).

**Jump to:** [Installation & imports](#installation-and-imports) · [Build failures](#build-failures) · [Simulation setup](#simulation-setup) · [Results & restarts](#results-and-restarts) · [Reporting a failure](#reporting-a-reproducible-failure)

## Installation and imports

| Symptom | Check or action |
| :--- | :--- |
| `hemelb: command not found` | Add your solver prefix's `bin/` to `PATH` (default `~/.local/hemelb/bin`) |
| `hlb-gmy-cli` or `hlb-*` command not found | Activate the conda environment chosen at install time (`conda activate gmy-tool`) |
| Conda environment already exists | Pass `--force-env` to replace it or `--env-name NEW` to create a separate one |
| Missing `HlbGmyTool.Model.Generation`, `hlb.utils.xdr`, or `BaseSite` | Install both packages with their compiled extensions and run from **outside** `geometry-tool/` and `python-tools/` |
| `vmtk` cannot be installed through `pip` | VMTK 1.5 is conda-only (see [manual geometry install](geometry-tool.md#installing-the-geometry-tool-manually)); without VMTK, the geometry tool automatically falls back to pure-VTK capping |
| macOS GUI reports `"needs access to the screen"` | Run `python geometry-tool/macos-fix-gui-launcher.py` so `hlb-gmy-gui` uses `python.app` |
| Architecture/linker mismatch on Apple Silicon | Keep the native `arm64` solver build separate from the Rosetta `osx-64` geometry-tool environment |
| Intel macOS Homebrew tries to compile GCC or CMake from source | Use `Scripts/install_hemelb.sh`, which skips upgrading preinstalled tools and installs precompiled `conda-forge` Open MPI into `$PREFIX/openmpi` |

Quick environment check:

```sh
command -v hemelb hemelb-confcheck mpirun
python -m pip --version
```

If `conda activate` is not initialized in your shell, run
`source "$(conda info --base)/etc/profile.d/conda.sh"` (or
`source "$HOME/miniforge3/etc/profile.d/conda.sh"`).

## Build failures

| Symptom | Check or action |
| :--- | :--- |
| Library not found | Pass [dependency hints](CMakeOptions.md#how-dependencies-are-found); `Code/` builds do not download missing libraries |
| TinyXML headers/API mismatch | This branch requires `tinyxml.h` from **TinyXML 2.x**, not `tinyxml2.h` |
| Dependency CMake rejected by CMake 4 | Bundled ParMETIS sets `CMAKE_POLICY_VERSION_MINIMUM=3.5`; use this branch's `dependencies/` files |
| Build killed or process limit exceeded | Lower `--jobs` (installer) or `-DHEMELB_SUBPROJECT_MAKE_JOBS` (super build) |
| Stale compiler or MPI paths after switching modules | Configure in a fresh build directory |
| CGAL 5.6 header compile error on modern Clang | Use the locked CGAL 5 environment; `geometry-tool` CMake patches a build-local copy of `iterator.h` automatically |

Always inspect the **first** configure or compiler error rather than only the
final `make` line. See [Build and run](main-application.md) for super-build vs.
code-only layouts.

## Simulation setup

| Message or symptom | Check or action |
| :--- | :--- |
| Geometry file does not exist | Check `<geometry><datafile path="..." /></geometry>` (relative paths resolve from the XML directory) |
| XML version or units rejected | Use `<hemelbsettings version="5">` and exact unit strings from [XML configuration](XmlConfiguration.md) |
| Boundary inconsistent with compile-time choice | Pressure requires `NASHZEROTHORDERPRESSUREIOLET`; velocity requires `LADDIOLET` (inlets and outlets are independent) |
| Geometry uses more inlets/outlets than configured | Preserve the iolet count and order generated with the `.gmy` |
| Unstable simulation / NaN blow-up | Check relaxation time `tau` with `hemelb-confcheck input.xml` (must satisfy `tau > 0.5`; aim for `>= 0.52`) |
| Too many MPI processes for fluid blocks | Reduce `mpirun -n` to at most the fluid-block count printed in the error |
| Output directory already exists | Pass a new `-out` path or remove the previous output directory |
| MPI launcher cannot start ranks | Check scheduler allocation and ensure `mpirun` matches the MPI linked into `hemelb` (on small hosts with Open MPI, add `--oversubscribe`) |

> [!TIP]
> Run `hemelb-confcheck --check-geometry input.xml` before launching MPI—it
> checks XML syntax, unit strings, boundary-model compatibility, LBM `tau`,
> `.gmy` readability, and iolet IDs in one step.

## Results and restarts

| Symptom | Check or action |
| :--- | :--- |
| Run finishes with no `.xtr` files | Add a `<properties><propertyoutput ...>` section (generated XML omits it by default) |
| No samples at the requested interval | Confirm `steps >= period` and check whether steady-flow convergence terminated early |
| CSV lacks a `timestep` column | Default output places timesteps in `#` comment headers; pass `--tidy` to `hlb-dump-extracted-properties` for a flat CSV with a `timestep` column, or use the [Python reader](python-tools.md#read-fields-in-python) |
| Appended binary VTU fails to open | Use `hlb-extracted-to-vtk` with `--format ascii` (default), `--format binary`, or `--format xdmf` (see [ParaView export](python-tools.md#export-for-paraview)) |
| VTK export places cells at wrong positions | Use `hlb-extracted-to-vtk` and ensure the run used a matching `.gmy`/`.xml` pair |
| Restart cannot find offset file | Pass `offsets=".../checkpoint_.off"` explicitly (see [Checkpoint workflow](checkpoints.md)) |
| Checkpoint geometry or distribution mismatch | Use the original `voxel_size`, `origin`, fluid sites, lattice, and matching `.off` file |
| Newer extraction version rejected | Bundled Python tools read versions **4 and 5**; use tools from the branch that wrote newer formats |

## Reporting a reproducible failure

Include:
- Branch and commit hash (`git rev-parse --short HEAD`)
- OS, architecture, compiler, and MPI versions
- Exact configure/install and launch commands
- First relevant error message (plus the XML and a minimal `.gmy` or `.pr2`/`.stl` reproducer if shareable)
