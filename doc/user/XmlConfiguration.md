# XML configuration reference

This reference documents fluid simulation inputs on `fix/hemelb-improvements`.

> [!IMPORTANT]
> This branch requires `<hemelbsettings version="5">` and uses **`mmHg`** for
> pressures (**`mmHg/m`** for gradients) and **`Pa`** for stress and traction.
> Do not enter pressures in Pa or reuse XML files from another branch without
> checking its units and version.

Start from the runnable [examples/first-run.xml](../../examples/first-run.xml)
and the [quick-start walkthrough](getting-started.md). Before launching MPI,
validate any configuration with `hemelb-confcheck`:

```sh
hemelb-confcheck input.xml                   # XML syntax, units, boundaries, and LBM tau check
hemelb-confcheck --check-geometry input.xml  # Also loads .gmy and verifies inlet/outlet IDs
```

> [!TIP]
> Run `hemelb-confcheck --check-geometry input.xml` before launching MPI: it
> prints `voxel_size`, `step_length`, viscosity, density, iolet counts, and
> the LBM relaxation time `tau` (failing if `tau <= 0.5` and warning if
> `tau < 0.52` or `tau > 2.0`) so you catch unstable grids before a run starts.

## Structure and units

Required children of `<hemelbsettings version="5">` are `<simulation>`,
`<geometry>`, `<inlets>`, `<outlets>`, and `<initialconditions>` (the inlet
and outlet containers may be empty). Optional sections are `<properties>`
(field outputs and checkpoints) and `<monitoring>`.

Quantities require exact `value` and `units` attributes. Vectors use a single
parenthesised `value`:

```xml
<step_length value="0.0001" units="s" />
<position value="(0.0,0.0,0.05)" units="m" />
<normal value="(0.0,0.0,1.0)" units="dimensionless" />
```

Relative input paths (`.gmy`, boundary data files, checkpoints) resolve
relative to the XML file. Output filenames are written under `<out>/Extracted/`.

## Simulation

| Child of `<simulation>` | Required | Units | Meaning / default |
| :--- | :--- | :--- | :--- |
| `stresstype` | Yes | *(none)* | Legacy required integer (`0`, `1`, or `2`); choose saved stress fields in `<properties>` |
| `step_length` | Yes | `s` | Physical duration of one timestep |
| `steps` | Yes | `lattice` | Final timestep of the simulation |
| `voxel_size` | Yes | `m` | Lattice spacing |
| `origin` | Yes | `m` | Physical position of lattice coordinate `(0,0,0)` |
| `extra_warmup_steps` | No | `lattice` | Extra warmup timesteps (default `0`) |
| `fluid_density` | No | `kg/m3` | Fluid density at lattice density 1 (default `1000`) |
| `fluid_viscosity` | No | `Pa.s` | Dynamic viscosity (default `0.004`) |
| `reference_pressure` | No | `mmHg` | Physical pressure at lattice density 1 (default `0`) |

Keep the `voxel_size` and `origin` generated with the `.gmy` file. Editing
them reinterprets the same integer lattice in physical space; to change grid
resolution, regenerate the `.gmy` and adjust `step_length` accordingly.

## Geometry

```xml
<geometry>
  <datafile path="mesh.gmy" />
</geometry>
```

The solver checks that the path is a regular file and validates all header,
compression, and site records at startup; see
[Geometry reading](../dev/geometry-reading.md).

## Inlets and outlets

Each `<inlet>` or `<outlet>` defines `<position>`, `<normal>` (non-zero,
unit-length, pointing into the fluid), and `<condition>`.

> [!WARNING]
> Do **not** reorder `<inlet>` or `<outlet>` blocks after generating the `.gmy`
> file. HemeLB matches them by 0-based position (`0, 1, 2, ...`), not by name,
> so reordering silently swaps boundary conditions between openings.

```xml
<inlet>
  <position value="(0.0,0.0,0.0)" units="m" />
  <normal value="(0.0,0.0,1.0)" units="dimensionless" />
  <condition type="pressure" subtype="cosine">
    <mean value="0.01" units="mmHg" />
    <amplitude value="0" units="mmHg" />
    <phase value="0" units="rad" />
    <period value="1" units="s" />
  </condition>
</inlet>
```

Inlet and outlet boundary implementations are compiled independently into the
executable:

- `NASHZEROTHORDERPRESSUREIOLET` requires `type="pressure"`.
- `LADDIOLET` requires `type="velocity"`.

Mismatches fail immediately in both `hemelb` and `hemelb-confcheck`; see
[CMake options — Lattice Boltzmann model](CMakeOptions.md#lattice-boltzmann-model).

### Pressure conditions

| `subtype` | Required children |
| :--- | :--- |
| `cosine` | `mean` (`mmHg`), `amplitude` (`mmHg`), `phase` (`rad`), `period` (`s`) |
| `file` | `<path value="pressure.txt" />` (columns: time in `s`, pressure in `mmHg`) |
| `multiscale` | `pressure` (`mmHg`), `velocity` (`m/s`), `<label value="..." />` |

### Velocity conditions

| `subtype` | Required children |
| :--- | :--- |
| `parabolic` | `radius` (`m`), `maximum` (`m/s`) |
| `womersley` | `radius` (`m`), `pressure_gradient_amplitude` (`mmHg/m`), `period` (`s`), `womersley_number` (`dimensionless`) |
| `file` | `<path value="velocity.txt" />`, `radius` (`m`) (columns: time in `s`, velocity in `m/s`) |

The geometry tool writes `pressure/cosine` by default and also supports
`velocity/parabolic` and `velocity/womersley` presets from the GUI, CLI, or
`.pr2` profile. Parabolic and Womersley profiles assume circular cross-sections;
for arbitrary shapes with per-site weights, see
[Non-cylindrical velocity inlets](non-cylindrical-velocity-inlets.md).

## Initial conditions

Provide exactly one of `<pressure>` or `<checkpoint>`.

**Uniform pressure (fluid at rest):**

```xml
<initialconditions>
  <pressure>
    <uniform value="0" units="mmHg" />
  </pressure>
</initialconditions>
```

**Fluid checkpoint restart:**

```xml
<initialconditions>
  <checkpoint file="results/Extracted/checkpoint_100.xtr"
              offsets="results/Extracted/checkpoint_.off" />
</initialconditions>
```

- `file` is required. If `offsets` is omitted, HemeLB replaces the `.xtr`
  extension with `.off`—pass `offsets` explicitly for checkpoint series whose
  shared offset file omits `%d`.
- Optional `<time value="100" units="lattice" />` selects a specific stored
  timestep (default: the last timestep in the file).
- See [Checkpoint workflow](checkpoints.md) for changing MPI rank counts and
  extending `steps`.

## Extracted properties

Generated XML has no `<properties>` section by default. Add one before
`</hemelbsettings>` to record fields or checkpoints:

```xml
<properties>
  <propertyoutput file="whole.xtr" period="100">
    <geometry type="whole" />
    <field type="velocity" />
    <field type="pressure" />
  </propertyoutput>
  <checkpoint file="checkpoint_%d.xtr" period="100" />
</properties>
```

`period` is a positive interval in lattice timesteps. Whole-domain extraction
scales with fluid-site count × saved frames; use a plane/surface selector or a
larger `period` on big meshes.

### Output modes

| `timestep_mode` | Behaviour |
| :--- | :--- |
| `multi` *(default)* | Appends all saved timesteps into one `.xtr` file |
| `single` | Writes one file per saved timestep; `file` must contain exactly one `%d` and no other `%` |

Single-timestep filenames zero-pad timesteps to at least 3 digits (more if
`steps` requires it); the shared `.off` filename strips `%d`. `<checkpoint>`
always writes single-timestep files containing one double-precision
`distributions` field.

### Geometry selectors

| `geometry type` | Children and selection |
| :--- | :--- |
| `whole` | None — all fluid sites |
| `surface` | None — fluid sites with at least one link crossing a wall |
| `plane` | `point` (`m`), `normal` (`dimensionless`), optional `radius` (`m`); sites within half a voxel of the plane |
| `line` | Two `point` children (`m`) defining endpoints |
| `surfacepoint` | One `point` (`m`) selecting a surface point |

Example plane selector:

```xml
<geometry type="plane">
  <point value="(0,0,0)" units="m" />
  <normal value="(0,0,1)" units="dimensionless" />
  <radius value="0.002" units="m" />
</geometry>
```

### Supported fields

Each `<field type="..." name="..." />` takes a required `type` and optional
output `name` (defaulting to `type`):

- **Flow:** `velocity` (`m/s`), `pressure` (`mmHg`), `distributions`
- **Stress & traction (`Pa`) / shear (`1/s`):** `vonmisesstress`,
  `shearstress`, `shearrate`, `stresstensor`, `traction`,
  `tangentialprojectiontraction`
- **Diagnostics:** `mpirank` (integer)

Standard fields write 32-bit floats (`mpirank` writes integers); use
`<checkpoint>` for full double-precision restart distributions. The
[Python tools](python-tools.md) automatically restore stored pressure offsets
from the header; see [Extraction format](../dev/file-formats/extraction.md).

## Monitoring

```xml
<monitoring>
  <incompressibility />
  <steady_flow_convergence tolerance="1e-6" terminate="true">
    <criterion type="velocity" value="0.01" units="m/s" />
  </steady_flow_convergence>
</monitoring>
```

- `<incompressibility />` monitors density/incompressibility checks.
- `<steady_flow_convergence>` compares relative velocity change against the
  reference `value`; set `terminate="false"` to log without stopping early.

> [!WARNING]
> `<steady_flow_convergence terminate="true">` is for **steady flows only**.
> Do not enable early termination on pulsatile or cardiac flows, or HemeLB can
> stop the simulation mid-cycle.

## Optional models

Resolved red blood cells, colloids, and multiscale coupling require matching
CMake build flags and model-specific XML blocks. See
[CMake options](CMakeOptions.md),
[large_cylinder_rbc.xml](../../Code/tests/resources/large_cylinder_rbc.xml),
and [Code/multiscale](../../Code/multiscale). Version 5 introduced the
`<checkpoint>` initial-condition and output elements.

## Next steps

- Run and validate your simulation in [Build and run](main-application.md#run).
- Export results for Python or ParaView in [Python tools](python-tools.md).
