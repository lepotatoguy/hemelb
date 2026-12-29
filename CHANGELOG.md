# Changelog

All notable changes in this fork relative to upstream
[`hemelb-codes/hemelb`](https://github.com/hemelb-codes/hemelb) commit
`432d3386` are documented here.

This changelog follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
conventions, grouped by subsystem so changes can be tracked cleanly across the
C++ solver, geometry tool, Python tools, installer, CI, and documentation.
Design notes live in [doc/dev/](doc/dev/README.md).

**Contents:** [Upgrade notes](#upgrade-notes) · [Added](#added) · [Changed](#changed) · [Fixed](#fixed) · [Security](#security) · [Tests](#tests) · [Verification record](#verification-record) · [Branch commit map](#branch-commit-map)

---

## [Unreleased] — `fix/hemelb-improvements`

### Upgrade notes

- **Zero-padded single-timestep filenames:** Single-timestep extraction files
  now use `%0*lu` zero-padding (minimum 3 digits, e.g. `checkpoint_100.xtr`).
  Previously they were padded with spaces, creating filenames containing
  spaces. Update any downstream scripts expecting space-padded names.
- **Branch format and unit conventions:** This branch reads **XML version 5**,
  writes **extraction/checkpoint version 5**, uses **`mmHg`** for pressure
  (`mmHg/m` for pressure gradients), and **`Pa`** for stress and traction. Do
  not mix inputs or tools from branches with different formats or units.
- **Stricter `.gmy` validation:** Corrupted headers, truncated blocks,
  trailing unread bytes, compressed blocks over `64 MiB`, and non-finite wall
  or iolet distances/normals are now rejected with an error instead of causing
  undefined behaviour or crashes.
- **Restricted legacy `.pro` loader:** Legacy pickle profiles are unpickled
  with an allow-listed loader accepting only known `HemeLbSetupTool` classes;
  arbitrary Python objects in `.pro` files are rejected.

---

### Added

#### Solver & CLI
- **Portable MPI checkpoint restarts (`Code/extraction/LocalDistributionInput.{h,cc}`):**
  Fluid checkpoints can now be restarted on a different MPI rank count than
  the run that wrote them, redistributing sites by integer 3D grid coordinate
  ([design note](doc/dev/checkpoint-restart.md), [user guide](doc/user/checkpoints.md)).
- **Pre-flight configuration & stability checker (`Code/confcheck.cc`):**
  `hemelb-confcheck` now prints LBM parameters (`voxel_size`, `step_length`,
  `steps`, fluid density, viscosity, iolet counts, and relaxation time `tau`),
  exits non-zero for unstable `tau <= 0.5`, warns for marginal `tau < 0.52` or
  `tau > 2.0`, and accepts `--check-geometry` to load and validate the
  referenced `.gmy` file and inlet/outlet IDs before launching MPI.

#### Geometry tool (`geometry-tool/`)
- **Boundary condition presets & GUI timing controls:** Added
  `pressure_cosine`, `velocity_parabolic` (`MaxSpeed`), and
  `velocity_womersley` (`PressureGradientAmplitude`, `WomersleyNumber`)
  support across `Iolets.py`, `XmlWriter.py`, `hlb-gmy-cli`
  (`--inlet-condition`, `--inlet-max-speed`, `--inlet-pgrad-amp`,
  `--inlet-womersley`), and `hlb-gmy-gui`, plus a GUI **Timing** panel
  (`TimeStepSeconds`, `DurationSeconds`, `PulsePeriodSeconds`) while keeping
  default `.pr2` compatibility.
- **Pure-VTK surface capping fallback (`OutputGeneration.py`):** When VMTK is
  not installed (e.g. Python 3.12/3.13 or native ARM64), a half-edge
  boundary-loop capper runs automatically, making VMTK optional in
  `geometry-tool/setup.py` and lifting the `<3.12` Python upper bound.
- **Full CLI profile overrides & help (`hlb-gmy-cli`):** Added `--stl`,
  `--stl-units`, `--seed`, `--timestep`, `--period`, `--duration`, `--voxel`,
  `--geometry`, `--xml`, and step-by-step `--help` documentation
  ([guide](doc/user/geometry-tool.md#run-the-command-line-generator)).
- **Pulse period in profiles:** Added optional `PulsePeriodSeconds` field
  (default `1 s`) for cosine pressure and Womersley velocity conditions.
- **Module entry point for legacy profile conversion:** `hlb-pro2pr2` can also
  be invoked via `python -m HlbGmyTool.scripts.pro_to_pr2`.
- **Silent geometry trap warnings:** CLI and GUI warn when an iolet lies
  outside the vessel, does not reach the surface, only just reaches the wall
  (`> 0.9 × radius`), or when the seed point lies outside the capped surface.

#### Python tools & ParaView export (`python-tools/`)
- **Direct ParaView VTU/PVD & XDMF export (`hlb-extracted-to-vtk`):**
  Converts `.xtr` files directly using physical coordinates and cell data
  without needing `.gmy`/`.xml`, with vectorized voxel-grid construction,
  unchanged-grid fast path, `--step-length`, `--format {ascii,binary,appended,xdmf}`
  (static-mesh XDMF sharing one binary mesh across timesteps), `--timesteps`,
  `--zero-pad`, `--overwrite`, and automatic partial-file cleanup on failure
  ([guide](doc/user/python-tools.md#export-for-paraview)).
- **Tidy CSV & timestep filtering (`hlb-dump-extracted-properties`):** Added
  `--help`, `--timesteps` (comma-separated or repeated), and `--tidy` (flat
  CSV with a header row and leading `timestep` column for pandas/spreadsheets).
- **Packaged voxel-to-STL converter (`hlb-gmy-to-stl`):** Added
  `hlb.converters.GmyToStl` as an installed console script (shared with
  `Scripts/gmy-to-stl.py`) with `--scale` and `--overwrite`.
- **Python 3.12 & 3.13 support (`hlb.utils.pyxdr`):** Replaced the removed
  stdlib `xdrlib` with a pure-Python XDR implementation verified byte-for-byte
  against `xdrlib`.

#### Installer, examples & CI
- **One-command cross-platform installer (`Scripts/install_hemelb.sh`):**
  Builds HemeLB and installs locked `gmy-tool` + `python-tools` environments
  on macOS (Apple Silicon & Intel) and Debian/Ubuntu Linux, with `--prefix`,
  `--jobs`, `--env-name`, `--env-prefix`, `--force-env`, `--cmake-arg`,
  `--no-system-deps`, `--no-gmy-tool`, `--no-gui`, and `--no-tests`
  ([guide](doc/user/install.md)).
- **Bundled quick-start cylinder example (`examples/`):** Added matching
  `first-run.stl`, `first-run.pr2`, `first-run.gmy`, and `first-run.xml`
  (with velocity, pressure, and checkpoint outputs enabled) plus
  [examples/README.md](examples/README.md).
- **Exact environment lock files:** Added `@EXPLICIT` locks
  (`geometry-tool/conda-lock/osx-64.txt` and `linux-64.txt`), pinned
  `geometry-tool/conda-environment.yml` (Python 3.11.8, VMTK 1.5.0,
  VTK 9.2.6, CGAL 5.6.1), and pinned `geometry-tool/pyproject.toml`.
- **Expanded CI workflows (`.github/workflows/`):** Added `install-script.yml`
  (Linux + macOS end-to-end install, quick-start example, headless Linux Xvfb
  GUI tests, Poiseuille flow regression), a **Clang ASan/UBSan** fluid
  unit-test job in `main-app.yml`, `feat/**` branch triggers, PR `paths`
  filters, and `concurrency` cancellation groups.

#### Documentation
- **Complete user & developer doc suite:** Added [doc/README.md](doc/README.md)
  (index, file/unit matrix, glossary), [getting-started.md](doc/user/getting-started.md),
  [install.md](doc/user/install.md), [checkpoints.md](doc/user/checkpoints.md),
  [troubleshooting.md](doc/user/troubleshooting.md),
  [doc/dev/README.md](doc/dev/README.md),
  [geometry-reading.md](doc/dev/geometry-reading.md),
  [checkpoint-restart.md](doc/dev/checkpoint-restart.md), and
  [paraview-validation.md](doc/dev/paraview-validation.md).
- **Full readability & accuracy overhaul:** Converted binary specs under
  `doc/dev/file-formats/` to byte-layout tables; added calibrated
  `NOTE`/`TIP`/`IMPORTANT`/`WARNING`/`CAUTION` callouts for genuine user traps
  and developer invariants; added language tags to all code blocks; verified
  0 broken relative links and anchors across all 24 Markdown files; updated
  [README.md](README.md) and [INSTALL](INSTALL).

---

### Changed

- **CMake 4 & Boost compatibility:** Added `CMP0135` and `CMP0167` policies in
  `CMakeLists.txt`, `dependencies/CMakeLists.txt`, and `Code/CMakeLists.txt`;
  configured bundled ParMETIS 4.0.2 with `CMAKE_POLICY_VERSION_MINIMUM=3.5`;
  updated `dependencies/Boost/find.cmake` to try `BoostConfig.cmake` first and
  fall back to `find_path(boost/version.hpp)` (`>= 107700`) synthesizing
  `Boost::headers` for header-only Boost 1.77; enabled single-pass super
  builds where compiled dependencies are found immediately.
- **Chunked CSV export (`hlb-dump-extracted-properties`):** Rewrote row
  formatting in chunks for flat memory usage and faster execution (`0.90 s` →
  `0.55 s` on 44,250 sites) while keeping default output byte-identical.
- **Cython 3 compatibility (`python-tools/`):** Set `# cython: language_level=3`
  with relative `from . cimport cxdr` across `.pxd`/`.pyx` sources, included
  `.pxd` files in sdist, and removed deprecated `tests_require` from
  `python-tools/setup.py`.
- **Poiseuille flow regression (`Code/tests/pythontests/poiseuilleflowtest.py`):**
  Ported to Python 3 and switched to stable LBM parameters (`0.5 mmHg`,
  `dt = 2e-4 s`, `2,500` steps, `tau ≈ 0.586`) with real exit-code checks,
  saved-timestep verification, and analytical velocity + wall shear stress
  assertions.
- **Merged fork `development` branch (24 commits, 2025-02-07 to 2025-05-08):**
  Cherry-picked the Vagrant script syntax fix, `"Successfully"` spelling fix,
  HemeXtract note, tutorial link, `.gitignore` entries, XML velocity-inlet
  units, and legacy `conda-lock/older/` lists while retaining this branch's
  restricted `.pro` unpickler, byte-identical dump speedup, and portable
  Poiseuille test.
- **CI runner matrix (`install-script.yml`):** Migrated retired `macos-14` to
  `macos-latest` on push/PR and gated legacy `macos-15-intel` (whose hosted
  runner pool frequently hits acquisition timeouts) to weekly `schedule` and
  manual `workflow_dispatch`.

---

### Fixed

#### Solver & MPI checkpoints (`Code/`)
- **Multi-rank checkpoint error deadlocks (`LocalDistributionInput.{h,cc}`):**
  Wrapped rank-0 header validation in `RunOnIORank`, broadcasting error
  messages before throwing so peer ranks never hang inside `MPI_Bcast`.
- **Checkpoint I/O & HPC scalability (`LocalDistributionInput.cc`):** Checked
  checkpoint and offset file existence before `MpiFile::Open`, fixed `%llu`
  format specifiers for `uint64_t`, scaled origin tolerance by
  `max(|voxelSize|, |origin[i]|)`, switched to collective `MpiFile::ReadAtAll`,
  hoisted round buffers for large rank counts, and guarded empty MPI
  collectives against null pointers.
- **Checkpoint geometry mismatch validation:** Rejected restarts whose
  checkpoint `voxel_size` or `origin` differs from the XML.
- **Missing `.gmy` & iolet ID crashes (`SimBuilder.cc`):** Checked regular-file
  existence on the I/O rank (broadcasting to all ranks) so missing files are
  named clearly instead of failing in `MpiFile.cc`; guarded negative and
  `INT_MAX` iolet IDs against out-of-bounds reads/segfaults and logged a
  warning when configured XML iolets have zero geometry sites.
- **Too many MPI ranks error (`BasicDecomposition`):** Used 64-bit integer
  cumulative fluid-site counts (replacing `float`, which lost precision past
  ~16.7M sites) and reported both counts plus the maximum usable `-n` when
  ranks exceed fluid blocks.
- **Empty MPI vector helpers (`InterfaceDelegationNet.h`):** Accepted empty
  vectors safely for zero-count gathers and all-to-all transfers.
- **Modern compiler builds:** Fixed AppleClang template call in `SimBuilder.h`
  and added missing `<cstdint>` in `Code/io/formats/geometry.h` for GCC 13+.

#### Geometry reader & writer (`Code/geometry/`, `geometry-tool/.../Generation/`)
- **Untrusted `.gmy` validation (`GeometryReader.{h,cc}`, `XdrMemReader`):**
  Cached `fileSize` across `ReadPreamble`/`ReadHeader`, enforced bounds checks
  in all build types (not debug-only `HASSERT`), verified zlib completion and
  exact uncompressed sizes, rejected trailing bytes, rejected non-finite
  wall/iolet cut distances and wall normals, and capped compressed blocks at
  `64 MiB`.
- **LookupTree hang (`LookupTree.cc`):** Fixed infinite loop on domains wider
  than 32,768 blocks.
- **GeometryWriter safety (`GeometryWriter.{h,cpp}`, `BlockWriter.cpp`):**
  Managed buffers with RAII (`std::unique_ptr`, deleted copy/move), wrote to a
  `.tmp` file with atomic rename on `Close()`, cleaned up `zlib` state on
  failure, checked every file I/O return value, enforced the `64 MiB` block
  cap, and rejected unknown link cut types in `GeometryGenerator`.

#### Geometry tool (CLI, GUI & build)
- **CLI input validation & cleanup:** Stopped missing STLs from segfaulting,
  rejected empty STLs and non-positive voxel/timing/normal values with exit
  status 2, handled bare filenames in `Profile.Save`, parsed unquoted YAML
  scientific notation (`1e-5`), shared legacy migration via
  `MigrateLegacyProfileFields`, and stopped leaving `exportedsurface.off` in
  the working directory.
- **Iolet intersection math:** Used squared radius and rejected hits outside
  the segment.
- **GUI stability & usability (`ProfileController.py`, `ToolPanel.py`, `View/`):**
  Staged profile loads atomically (so failed loads preserve the active profile
  and reloading no longer drops iolets), fixed scrolling on small windows,
  batched redraws per wx event, preserved macOS preview after edits, avoided
  name collisions for new iolets, fixed phase label from degrees to radians,
  hid the **DEBUG** button unless launched from a terminal, always closed the
  progress dialog on error, and fixed `--help` typos.
- **CGAL 5.6 & VMTK pip builds:** Configured CMake to search `$CONDA_PREFIX`
  first (avoiding Homebrew CGAL 6), compiled against a build-local patched
  copy of `CGAL/boost/graph/iterator.h` for modern Clang without mutating the
  conda environment, and removed the need for `bodge-packages-for-setuptools.sh`.

#### Python tools (`python-tools/`)
- **VTK 9.6 ASCII writer segfault (`ExtractedPropertyToVtk.py`):** Replaced
  implicit constant cell-type arrays (`SetCells(VTK_VOXEL, ca)`) with explicit
  `vtkUnsignedCharArray` + `vtkCellArray.SetData(offsets, connectivity)` and
  native byte order.
- **CLI `--timesteps` argument parsing:** Switched from greedy `nargs="+"` to
  `action="append"` with comma-separated parsing so positional `input.xtr` is
  never swallowed.
- **Vector columns & error reporting (`ExtractedPropertyTextDump.py`):** Split
  vector fields into separate columns and reported missing files in one line.

#### Installer & CI
- **Apple Silicon Rosetta builds (`Scripts/install_hemelb.sh`):** Exported
  resolved Xcode CLT `CC`, `CXX`, `SDKROOT`, `-arch x86_64`, and `CMAKE_ARGS`
  so Rosetta `x86_64` builds do not fail on `arm64`-only `libxcrun.dylib`, and
  stopped mutating locked macOS conda packages when `python.app` is already
  present in the lock.
- **Intel macOS Homebrew bottle removal (`Scripts/install_hemelb.sh`):**
  Skipped upgrading already-installed Homebrew tools (`cmake`, `git`,
  `pkg-config`), disabled Homebrew auto-update/dependent checks, and installed
  precompiled `conda-forge` Open MPI into `$PREFIX/openmpi` (with
  `$PREFIX/bin/{mpirun,mpiexec}` wrappers) when MPI is absent on `x86_64`
  macOS instead of compiling CMake and GCC 16 from source.
- **macOS Bash 3.2 & Miniforge checksums (`Scripts/install_hemelb.sh`):**
  Guarded empty `"${CMAKE_EXTRA_ARGS[@]}"` expansion under `set -u` for macOS
  `/bin/bash` 3.2 and resolved versioned `Miniforge3-<tag>-MacOSX-<arch>.sh`
  assets + `.sha256` sidecars via HTTP redirect.
- **Headless Linux GUI tests & small-runner MPI (`install-script.yml`):**
  Replaced racy `xvfb-run` with direct `Xvfb :99` + `/tmp/.X11-unix/X99`
  socket-readiness polling (`GDK_BACKEND=x11`), and added `--oversubscribe`
  for `ctest` on `<4`-core hosts.
- **Poiseuille silent false-pass:** Fixed `poiseuilleflowtest.py` ignoring
  non-zero solver exit codes when unstable parameters aborted with 0 saved
  timesteps.
- **Documentation & link fixes:** Fixed broken/inverted/Trac-era links,
  duplicated paragraphs in `doc/dev/file-formats/geometry.md`, typos, and XML
  velocity-condition unit docs.

---

### Security

- **Restricted `.pro` unpickler:** Blocks arbitrary code execution when
  opening untrusted legacy `.pro` pickle files.
- **Miniforge SHA-256 verification:** Downloads Miniforge installers into a
  `mktemp -d` directory and verifies their `.sha256` checksums before
  execution.
- **Untrusted `.gmy` input bounds:** Validates header arithmetic, compressed
  buffer limits (`64 MiB`), XDR bounds in release builds, and finite floats.
- **CI script injection prevention:** Stopped expanding PR branch names inside
  shell scripts in `.github/actions/get-tests-repo/action.yml`.

---

### Tests

- **C++ Catch2 unit tests (`hemelb-tests`):** 90 test cases, 32,453 assertions
  covering geometry header/decompression/truncation/non-finite validation,
  bounds-checked XDR reads, lookup tree `> 32,768` blocks, 64-bit
  decomposition & too-many-processes errors, iolet ID bounds & zero-site
  warnings, and 4-rank empty MPI collectives.
- **CTest targets (`ctest`):** Runs `hemelb-tests`, `confcheck-four-cube`
  (`hemelb-confcheck --check-geometry`), and `checkpoint-restart-mpi`
  (`2→1`, `1→2`, `2→4`, `1→1` restarts plus 1- and 2-rank rejection checks
  with deadlock timeouts).
- **End-to-end Poiseuille flow (`Code/tests/pythontests/poiseuilleflowtest.py`):**
  Generates geometry with `hlb-gmy-cli`, runs HemeLB on 4 ranks, checks exit
  code and saved timesteps, and validates both analytical velocity and wall
  shear stress.
- **Geometry tool (`geometry-tool/tests/`):** 86 tests covering CLI flags,
  profile serialization/migration, velocity presets, pure-VTK capping
  fallback, silent-problem warnings, and wxPython GUI layout/timing/profile
  reloading (tested locally on macOS and headless under Xvfb on Linux CI).
- **Python tools (`python-tools/tests/`):** 47 tests covering `pyxdr` vs
  `xdrlib`, extraction v4/v5, chunked & `--tidy` CSV dumps, `hlb-gmy-to-stl`,
  and VTU/PVD/XDMF round-trips (verified on both VTK 9.2.6 and VTK 9.6.1).
- **Sanitizers:** Clang AddressSanitizer + UndefinedBehaviorSanitizer fluid
  unit-test job in `main-app.yml`.

---

## Verification record

Every row below records an actual run; nothing is estimated.

On `2026-09-28`, the initial 53-commit history was squashed into five
component commits (`pre-squash-2026-09-28` tag preserves the original hashes).
On `2026-12-29`, the subsequent hardening, feature, installer, CI, and doc
pass was consolidated into `0c343737` + one docs commit. "Byte-identical"
means output files were compared byte for byte against the stated reference.
Local runs are on Apple Silicon macOS unless noted otherwise.

### Main application (C++)

| Date | Change / commit | Platform | What was run | Result |
| :--- | :--- | :--- | :--- | :--- |
| 2026-09-27 | 64-bit decomposition (`11eee676`, `f2d0deba`) | macOS | `hemelb-tests`; `large_cylinder` 200 steps on 4 ranks vs upstream `432d3386` | 77 cases, 32,403 assertions passed; byte-identical `whole.xtr` |
| 2026-09-27 | Lookup tree & I/O guards (`6f3ca6fe`) | macOS | `hemelb-tests`; `large_cylinder` | 79 cases, 32,411 assertions passed; byte-identical |
| 2026-09-27 | Geometry validation & empty MPI buffers (`1ddfd2e8`) | macOS | `hemelb-tests` + 4-rank empty-gather test; `large_cylinder` | 87 cases, 32,443 assertions passed; byte-identical |
| 2026-09-27 | Portable MPI checkpoint restart (`2a0c3dbb`, `8548b4c4`) | macOS | `checkpoint_restart_mpi.py` (`2→1`, `1→2`, `2→4`, `1→1`) | All rank combinations matched step 4 exactly; 73 cases passed |
| 2026-09-28 | Clear errors & checkpoint geometry check (`739df888`) | macOS | `hemelb-tests`; `ctest`; SixBranch outlet mismatch; `four_cube` on 2 ranks; missing `.gmy` | 89 cases, 32,448 assertions passed; clean error messages (no segfault) |
| 2026-09-28 | Stricter `.gmy` reader on 17 real files | macOS | 17 geometries (up to 2,010,048 sites) vs `432d3386` reader | Identical active blocks, fluid sites, and outcomes |
| 2026-12-29 | Hardening, `confcheck`, Boost 1.77, ASan/UBSan (`0c343737`) | macOS (AppleClang, CMake 4) | `ctest` (`hemelb-tests`, `confcheck-four-cube`, `checkpoint-restart-mpi` 1- & 2-rank rejections); `poiseuilleflowtest.py` (4 ranks) | 3/3 CTest passed (90 cases, 32,453 assertions); Poiseuille 3/3 passed (velocity + WSS) |

### Installer

| Date | Change / commit | Platform | What was run | Result |
| :--- | :--- | :--- | :--- | :--- |
| 2026-09-27 | Install script (`c4bd8579`–`e24ff725`) | macOS (Apple Silicon) | Fresh clone, `install_hemelb.sh --no-system-deps` | Built & installed; 87 cases passed; `hlb-gmy-gui` uses framework Python |
| 2026-09-27 | Forced bundled ParMETIS + TinyXML | macOS | Manual super build (`DEPS_*=Build`); `large_cylinder` 50,000 steps on 4 ranks | Built, tested, and completed (203 s) |
| 2026-09-27 | Install script (`a6ae73ee`) | Ubuntu 24.04 amd64 (Docker) | Full `install_hemelb.sh` + `large_cylinder` 200 steps on 4 ranks | 87 cases passed; Miniforge, conda env, and tools installed |
| 2026-09-28 | Intel macOS CI | GitHub `macos-15-intel` | Full install (`osx-64` lock), simulation, tools, Poiseuille test | Passed (89 cases, Poiseuille 3/3) |
| 2026-12-29 | Bash 3.2, Miniforge `.sha256`, Rosetta CLT, Xvfb (`43a60543`, `76f57136`, `a8dff626`) | GitHub `macos-latest` (`52489353857`) & `ubuntu-24.04` (`52502769796`) | Full install, 3/3 `ctest`, simulation, `examples/first-run.*` + exports, Linux Xvfb GUI (9/9), Poiseuille (3/3) | Passed end-to-end on both `ubuntu-24.04` and `macos-latest` |

*Not tested:* Debian (only Ubuntu 24.04), older Ubuntu releases, Linux ARM64,
and non-`apt` distributions.

### Geometry tool & Python tools

| Date | Change / commit | Platform | What was run | Result |
| :--- | :--- | :--- | :--- | :--- |
| 2026-09-27 | `hlb-gmy-cli`, GUI fixes, open/closed STL (`68ac81bc`–`8eb12d75`) | macOS, Python 3.11 | Test suite, live GUI button events, open vs closed tube, invalid inputs | 41 tests passed; `test.gmy` byte-identical; clean exit 2 errors |
| 2026-09-28 | Lock files, CGAL header workaround, VMTK pip (`1cb3e02c`–`29a5d0be`) | macOS (`osx-64` & `linux-64` solves) | Lock solves (220 / 266 packages), plain `pip install './geometry-tool[gui]'`, both test suites | Geometry 59 passed; Python 31 passed |
| 2026-09-27–28 | `pyxdr`, Cython 3, `.pxd` sdist, dump speedup (`955870ea`, `0c696dd7`, `72403769`) | macOS, Python 3.11 & 3.13 | `pyxdr` vs `xdrlib` (3,000 random streams), clean `git archive` tox | All byte-identical; 29–31 passed on 3.11, 20 passed / 9 skipped on 3.13 |
| 2026-10-02 | ParaView GUI validation (`05213b9e`) | macOS (ParaView 5.13.3 arm64) | `examples/first-run.*` → `hlb-extracted-to-vtk` → ParaView GUI | 2,400 cells, 3,131 points round-tripped; GUI rendering & time stepping verified |
| 2026-12-29 | Presets, Timing panel, pure-VTK capper, VTK 9.6 fix, XDMF, `--tidy`, `hlb-gmy-to-stl` (`0c343737`) | macOS (`osx-64` lock VTK 9.2.6 + Python VTK 9.6.1) | `pythonw -m pytest` (geometry-tool); `pytest` with `HEMELB_TESTS_DIR` (python-tools) | Geometry tool **86/86 passed** (incl. GUI & pure-VTK fallback); Python tools **47/47 passed** + XDMF round-trip on VTK 9.2.6 & 9.6.1 |

### Continuous integration

| Date | Commit | Workflows | Result |
| :--- | :--- | :--- | :--- |
| 2026-09-27 | `86baf636` | All 4 workflows (first full fork run) | All passed |
| 2026-09-28 | `7864e1d0` / `29a5d0be` | All 4 workflows (22 → 23 jobs) | All 23/23 jobs passed |
| 2026-12-29 | `0c343737` | `Main application` (`52501332088`, 8 jobs incl. Clang ASan/UBSan), `Python tools` (`52501332016`, 7 jobs), `Geometry tool` (`52501332055`, 6 jobs) | **21/21 jobs passed** (`ubuntu-24.04` & `macos-latest` install jobs also passed on identical installer code in `52502769796` / `52489353857`) |

Documentation-only commits do not trigger CI workflows; they are verified
locally with `Scripts/checkCopyright.py`, `Scripts/check_once_guards.py`, and
a link/anchor check across all 24 Markdown files.

---

## Branch commit map

Logical commits on `fix/hemelb-improvements` above upstream `432d3386`:

| Commit | Summary |
| :--- | :--- |
| `179d04d5` | Harden geometry reading, 64-bit decomposition, and portable MPI checkpoint restart |
| `6b47e059` | Repair geometry tool CLI/GUI workflows and pin locked conda/pip environments |
| `ba70a278` | Support Python 3.12/3.13 (`pyxdr`, Cython 3) and repair extraction utilities |
| `ec2c63d7` | Add portable `Scripts/install_hemelb.sh` installer and component CI workflows |
| `5435d5b9` – `f791ff76` | Bundle `examples/first-run.*`, add `hlb-extracted-to-vtk`, validate ParaView 5.13.3 GUI, port GUI redraw fixes, clarify mmHg/Pa conventions, refresh docs |
| `0c343737` | Harden MPI checkpoints, geometry reader/writer, `hemelb-confcheck` stability & `--check-geometry`, velocity presets, pure-VTK capping, VTK 9.6 fix & XDMF export, Intel/Apple Silicon installer fixes, ASan/UBSan & Xvfb CI |
| *HEAD* | Refine user and developer guides with targeted callouts and comprehensive changelog |
