# HemeLB developer guide

Start with [Build and run](../user/main-application.md) and
[CMake options](../user/CMakeOptions.md). These notes apply to
`fix/hemelb-improvements` (**XML v5**, **pressure in mmHg**, **extraction v5**).

## Repository layout

| Directory | Contents |
| :--- | :--- |
| `Code/` | C++20 MPI solver, `hemelb-confcheck`, and Catch2/MPI tests (`Code/tests/`) |
| `geometry-tool/` | `hlb-gmy-gui`, `hlb-gmy-cli`, `.pr2`/`.pro` profile models, and C++ voxelisation extension |
| `python-tools/` | `hlb` parsers, CSV/VTK/XDMF/STL exporters, and Cython extensions |
| `dependencies/`, `CMake/` | Super-build dependency rules, CMake find modules, and shared options |
| `Scripts/` | Cross-platform installer (`install_hemelb.sh`), copyright and header-guard checks |
| `examples/` | Bundled quick-start cylinder STL, `.pr2`, `.gmy`, and `.xml` |
| `doc/` | User guides, binary format specifications, and implementation notes |

## Implementation references

- [Geometry reading, validation, and decomposition](geometry-reading.md)
- [Checkpoint loading across MPI rank counts](checkpoint-restart.md)
- [ParaView validation notes](paraview-validation.md)
- Binary file formats: [Geometry](file-formats/geometry.md) ·
  [Extraction](file-formats/extraction.md) ·
  [Offsets](file-formats/offset.md) ·
  [Legacy geometry](file-formats/old-geometry.md)
- [Legacy and abandoned components](legacy-code.md)
- [Changelog](../../CHANGELOG.md)

## How to run the tests

### Solver C++ & MPI tests

```sh
# Code-only build (with HEMELB_BUILD_TESTS=ON)
ctest --test-dir build-code --output-on-failure

# Top-level super build
ctest --test-dir build/hemelb-prefix/src/hemelb-build --output-on-failure
```

CTest registers:
1. `hemelb-tests` — Catch2 C++ unit test suite.
2. `confcheck-four-cube` — `hemelb-confcheck --check-geometry` pre-flight test.
3. `checkpoint-restart-mpi` *(when Python 3 is found)* — runs
   `Code/tests/checkpoint_restart_mpi.py` across 2→1, 1→2, 2→4, and 1→1 rank
   restarts plus 1- and 2-rank rejection checks (mismatched voxel size/origin,
   missing checkpoint, missing target timestep) with deadlock timeouts.

Run the restart script standalone against an installed binary:

```sh
MPIRUN_FLAGS=--oversubscribe python3 Code/tests/checkpoint_restart_mpi.py --hemelb /path/to/hemelb
```

For RBC-enabled builds, also run the parallel RBC suite:

```sh
mpirun -n 4 build-code/tests/mpi_redblood_tests
```

### Geometry tool & Python tools

> [!TIP]
> Always run geometry tests from `geometry-tool/tests/` (running from
> `geometry-tool/` shadows the installed compiled extension with the source
> tree), and always pass an **absolute** path for `HEMELB_TESTS_DIR` when
> running `tox` in `python-tools/`.

```sh
cd geometry-tool/tests
pytest
# On macOS (to include wxPython GUI tests):
"$CONDA_PREFIX/python.app/Contents/MacOS/python" -m pytest
```

For `python-tools` (uses `tox` and external fixtures from
[hemelb-codes/hemelb-tests](https://github.com/hemelb-codes/hemelb-tests);
pass an **absolute** path for `HEMELB_TESTS_DIR`):

```sh
cd python-tools
HEMELB_TESTS_DIR=/abs/path/to/hemelb-tests tox -e py311
```

### End-to-end & regression suites

| Suite | How to run / reference |
| :--- | :--- |
| Analytical Poiseuille flow (velocity + wall shear stress) | `HEMELB_EXECUTABLE=/path/to/hemelb python Code/tests/pythontests/poiseuilleflowtest.py -v` (in `gmy-tool`) |
| Stored fluid & checkpoint regression fixtures | External `hemelb-tests` repo; see [main-app.yml](../../.github/workflows/main-app.yml) |
| Full install, quick-start example, Linux Xvfb GUI, and Poiseuille flow | [install-script.yml](../../.github/workflows/install-script.yml) |
| Walkthrough smoke tests | [Quick start](../user/getting-started.md) and [Checkpoints](../user/checkpoints.md) |

## CI coverage and quality checks

Workflows trigger on pushes to `main`, `fix/**`, `feat/**`, and `feature/**`
(filtered by relevant paths), plus pull requests, weekly schedules, and manual
dispatch.

| Workflow | Configured coverage |
| :--- | :--- |
| [Main application](../../.github/workflows/main-app.yml) | Copyright/header-guard checks; GCC 11/12/13 fluid & RBC builds; Clang ASan/UBSan fluid tests; unit, confcheck, and MPI restart tests |
| [Geometry tool](../../.github/workflows/gmy-tool.yml) | Python 3.8–3.11 generation/profile tests; Black 22 Python lint; `clang-format` C++ lint |
| [Python tools](../../.github/workflows/py-hemetools.yml) | Python 3.8–3.13 `tox` tests (including VTK/XDMF/CSV exporters); Black 22 lint |
| [Install script](../../.github/workflows/install-script.yml) | `ubuntu-24.04` (including headless Xvfb GUI tests) and `macos-latest` (Apple Silicon + Rosetta 2) on push/PR; adds `macos-15-intel` on weekly schedule/dispatch |

Run repository checks locally before pushing:

```sh
python3 Scripts/checkCopyright.py
python3 Scripts/check_once_guards.py
```

Also respect `black~=22.0` for edited Python files in `geometry-tool/` and
`python-tools/`, and `.clang-format` for C++ files under
`geometry-tool/HlbGmyTool/Model/Generation/`.

## Updating dependencies

- Bundled C++ fallback URLs/versions: `dependencies/<Name>/build.cmake`.
- Conda tool pins: `geometry-tool/conda-environment.yml` and exact
  `@EXPLICIT` platform locks in `geometry-tool/conda-lock/{osx-64,linux-64}.txt`.
- Pip build-isolation pins: `geometry-tool/pyproject.toml`.

When bumping versions:
1. Update the pin source and regenerate both platform locks consistently.
2. Verify each target platform creates the environment and builds/tests both
   Python packages cleanly.
3. Update [INSTALL](../../INSTALL) and [CHANGELOG.md](../../CHANGELOG.md) with
   what changed and what was actually verified.

## Documentation guidelines

Keep CLI flags, CMake options, and XML schemas aligned with the code. After
changing `examples/` or walkthroughs, re-run the example and verify all local
Markdown links and `#anchors`. Local `research/` directories are gitignored
and excluded from distributed docs.
