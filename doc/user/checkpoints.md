# Save and restart a fluid checkpoint

Checkpoints store every fluid site's full double-precision distributions in
extraction format version 5 alongside a companion `.off` offset file. You can
resume a simulation on a **different number of MPI ranks** as long as the
geometry and lattice match.

This guide covers fluid checkpoints (not red blood cell or colloid state).

## Save checkpoints

Add a `<checkpoint>` entry inside `<properties>`:

```xml
<checkpoint file="checkpoint_%d.xtr" period="100" />
```

- `file` must include exactly one `%d` and no other `%` characters.
- Timesteps are zero-padded to at least 3 digits (more if `steps` requires it)
  and written under `<out>/Extracted/`.
- For a 200-step run, step 100 writes `checkpoint_100.xtr` and a shared offset
  file `checkpoint_.off` (`%d` removed). **Keep both files.**

The bundled [examples/first-run.xml](../../examples/first-run.xml) already has
this enabled; complete [Quick start](getting-started.md) before trying the
restart below.

## Resume the first-run example

Inside the folder containing `first-run.xml` and `results/`, create
`restart.xml` pointing `<initialconditions>` at step 100:

```sh
python - <<'PYCODE'
import xml.etree.ElementTree as ET

tree = ET.parse("first-run.xml")
initial = tree.getroot().find("initialconditions")
initial.clear()
ET.SubElement(initial, "checkpoint",
              file="results/Extracted/checkpoint_100.xtr",
              offsets="results/Extracted/checkpoint_.off")
tree.write("restart.xml", encoding="utf-8", xml_declaration=True)
PYCODE
```

Validate and launch on 4 ranks (the original run used 2 ranks):

```sh
hemelb-confcheck --check-geometry restart.xml
mpirun -n 4 hemelb -in restart.xml -out resumed
```

> [!NOTE]
> `<steps value="200" />` sets the **final** timestep number, not how many
> extra steps to run. Resuming from step 100 with `steps="200"` runs 100 more
> steps (100 → 200); set `steps="300"` if you want 200 more steps.

Always pass a new `-out` directory, and keep checkpoint paths relative to
`restart.xml`.

> [!IMPORTANT]
> Always keep both `checkpoint_XXX.xtr` **and** the shared `checkpoint_.off`
> file, and pass `offsets=".../checkpoint_.off"` explicitly. If `offsets` is
> omitted, HemeLB looks for `checkpoint_XXX.off` instead of `checkpoint_.off`
> and fails to open it.

## Select a specific saved timestep

By default, HemeLB loads the last timestep in the checkpoint file. To pick a
specific timestep explicitly, add `<time>` beside `<checkpoint>`:

```xml
<initialconditions>
  <checkpoint file="saved.xtr" offsets="saved.off" />
  <time value="100" units="lattice" />
</initialconditions>
```

The requested timestep must exist in the file (otherwise all ranks abort
cleanly without deadlocking).

## Compatibility requirements

| Requirement | Verified by loader? |
| :--- | :--- |
| Matching `voxel_size` and `origin` | Yes (within `1e-9 × max(|voxel_size|, |origin[i]|)`) |
| Identical fluid site coordinates (no missing/duplicate/invalid sites) | Yes |
| Same number of lattice distributions per site | Yes |
| Version 5 checkpoint, single `distributions` field, `double`, no field offsets | Yes |
| Matching `.xtr` and `.off` from the same output series | Yes |
| Identical viscosity, boundary conditions, and collision kernel | **No — preserve original config & binary** |

> [!WARNING]
> The checkpoint loader checks geometry and lattice metadata, **not** fluid
> viscosity, boundary conditions, or the collision kernel. Keep the original
> XML settings and solver binary so the restarted run continues the same
> physics. (Version 5 checkpoints are required; Python v4 extraction support
> does not apply to native restarts.)

## Next steps

- Read the redistribution algorithm and multi-rank test suite in
  [Developer guide — Checkpoint restart](../dev/checkpoint-restart.md).
- Hit a mismatch or missing-file error? Check [Troubleshooting](troubleshooting.md#results-and-restarts).
