# Quick start: a cylinder with field output

Run the bundled cylinder case end-to-end to check that the solver and analysis
tools work together.

## 1. Copy the example into a working folder

Install HemeLB using the [installation guide](install.md), then run these
commands from the repository root (adjust the prefix if you customised it):

```sh
export PATH="$HOME/.local/hemelb/bin:$PATH"
conda activate gmy-tool

mkdir -p "$HOME/hemelb-first-run"
cp examples/first-run.* "$HOME/hemelb-first-run/"
cd "$HOME/hemelb-first-run"
```

Keep `first-run.xml` and `first-run.gmy` in the same folder. The example
([examples/first-run.xml](../../examples/first-run.xml)) runs 200 timesteps and
saves velocity, pressure, and checkpoints every 100 steps.

## 2. Run the simulation

```sh
mpirun -n 2 hemelb -in first-run.xml -out results
```

> [!WARNING]
> HemeLB refuses to overwrite an existing `-out` folder and will stop
> immediately if `results/` already exists. Pick a new output name or delete
> the old folder before re-running.

A successful run writes:

| File | Purpose |
| :--- | :--- |
| `results/report.txt`, `results/report.xml` | Run summary, configuration, and timings |
| `results/Extracted/whole.xtr` | Velocity (`m/s`) and pressure (`mmHg`) samples |
| `results/Extracted/whole.off` | Companion byte offsets for `whole.xtr` |
| `results/Extracted/checkpoint_100.xtr` | Fluid distributions at step 100 |
| `results/Extracted/checkpoint_200.xtr` | Fluid distributions at step 200 |
| `results/Extracted/checkpoint_.off` | Shared offset file for the checkpoint series |

## 3. View the results

Export to CSV:

```sh
hlb-dump-extracted-properties results/Extracted/whole.xtr whole.csv
```

Default output separates timesteps with `#` comment headers (add `--tidy` for
a flat CSV with a leading `timestep` column for pandas or spreadsheets).

Export for ParaView:

```sh
hlb-extracted-to-vtk results/Extracted/whole.xtr whole --step-length 0.0001
```

Open `whole.pvd` in **ParaView 5.13.3 GUI (tested)**, click **Apply**, and
select `pressure` or `velocity` (**Magnitude**) under cell data.

> [!TIP]
> Use `hlb-dump-extracted-properties ... --tidy` for a flat CSV with a
> `timestep` column (ready for pandas or Excel), and `hlb-extracted-to-vtk ...
> --format binary` (or `--format xdmf`) for much smaller ParaView exports on
> large multi-timestep runs. See [Export for ParaView](python-tools.md#export-for-paraview).

## Next steps

- [Save and resume from a checkpoint](checkpoints.md) using the checkpoint files you just created.
- [Prepare your own STL geometry](geometry-tool.md) with `hlb-gmy-gui` or `hlb-gmy-cli`.
- [Configure outputs and boundary conditions](XmlConfiguration.md) in your XML.
