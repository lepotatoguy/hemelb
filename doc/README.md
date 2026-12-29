# HemeLB documentation

> [!NOTE]
> These guides apply to `fix/hemelb-improvements`: **XML version 5**,
> **pressure in mmHg**, **stress/traction in Pa**, and **extraction/checkpoint
> version 5** (the Python reader accepts extraction versions 4 and 5). Other
> branches may use different formats or units—check `git branch --show-current`
> before following a guide.

## Recommended reading path

1. [Install HemeLB and its tools](user/install.md).
2. [Run the quick-start cylinder example](user/getting-started.md) and inspect the output.
3. [Generate a geometry](user/geometry-tool.md) from your own STL surface.
4. [Configure the simulation](user/XmlConfiguration.md) (boundaries, units, and field output).
5. [Run the simulation](user/main-application.md#run) (using `hemelb-confcheck --check-geometry` first).
6. [Analyse and export results](user/python-tools.md) in Python, CSV, VTU, or XDMF for ParaView.
7. *(Optional)* [Save and resume checkpoints](user/checkpoints.md) across runs or MPI rank counts.

## All guides

| Task | Guide |
| :--- | :--- |
| Manual builds or HPC cluster modules | [Build and run](user/main-application.md) |
| Choose lattice, collision model, or boundaries | [CMake options](user/CMakeOptions.md) |
| Configure per-site velocity weights | [Non-cylindrical velocity inlets](user/non-cylindrical-velocity-inlets.md) |
| Explore the bundled STL/profile/GMY/XML case | [Example files](../examples/README.md) |
| Diagnose install, build, or runtime errors | [Troubleshooting](user/troubleshooting.md) |
| Run test suites or contribute code | [Developer guide](dev/README.md) |
| Inspect binary file layouts | [Geometry](dev/file-formats/geometry.md), [Extraction](dev/file-formats/extraction.md), [Offsets](dev/file-formats/offset.md) |
| Review branch changes | [Changelog](../CHANGELOG.md) |

## Files and units

All physical inputs and outputs on this branch follow consistent units while
the solver computes internally in lattice units:

- **Pressure:** `mmHg` (gradients in `mmHg/m`)
- **Stress and traction:** `Pa`
- **Velocity:** `m/s` · **Length:** `m` · **Time:** `s` · **Phase:** `rad`

| File | Purpose | Units and conventions |
| :--- | :--- | :--- |
| `.stl` | Triangulated vessel surface | Coordinates use the units selected in the geometry profile (`m`, `mm`, or `µm`) |
| `.pr2` | YAML geometry profile | Centres, radii, seed point, and voxel size in STL units; timing in seconds |
| `.gmy` | Voxelised geometry and boundary links | Integer lattice coordinates; physical origin and voxel size come from the XML |
| `.xml` | Simulation configuration | Version 5: positions in `m`, times in `s`, pressures in `mmHg` |
| `.xtr` | Extracted fields or checkpoints | Version 5 output; velocity in `m/s`, pressure in `mmHg`, integer grid coordinates |
| `.off` | Companion extraction offsets | Byte offsets per writer MPI rank; required when loading checkpoints |

A standard run creates `report.txt`, `report.xml`, and `Extracted/` inside the
`-out` directory. Field files are written only when `<properties>` requests
them; see [Build and run](user/main-application.md#run).

## Glossary

| Term | Meaning |
| :--- | :--- |
| **Lattice site** | A point on the regular 3D simulation grid; fluid sites hold the simulated fluid |
| **Voxel size** | Physical distance between neighbouring lattice sites |
| **Block** | A cubic group of sites distributed across MPI ranks (8×8×8 sites from the geometry tool) |
| **Iolet** | An inlet or outlet defined by its position, inward normal, and boundary condition |
| **Seed point** | A point strictly inside the fluid region used to keep the matching surface component during geometry generation |
| **MPI rank** | One parallel process in a solver run |
| **Extraction** | Physical fields sampled at selected sites and timesteps |
| **Checkpoint** | Double-precision fluid distributions saved for restarting a run (keep the matching `.off` file) |

## For developers

See the [developer guide](dev/README.md) for build layouts, test suites, and
CI coverage. Deep-dive notes cover [geometry reading](dev/geometry-reading.md),
[checkpoint restart](dev/checkpoint-restart.md),
[ParaView validation](dev/paraview-validation.md), and
[legacy components](dev/legacy-code.md). Historical cluster notes live in
[ARCHER2 build notes](user/machine-specific-build-notes/archer2.md).
