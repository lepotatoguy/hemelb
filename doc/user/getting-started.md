# Quick start: a cylinder with field output

Run the bundled cylinder case end-to-end to verify that the solver, geometry
inputs, and Python export tools work together.

## 1. Prepare a working folder

Install HemeLB via the [installation guide](install.md), then copy the example
files out of the repository root (adjust the solver prefix if you customised
it):

```sh
export PATH="$HOME/.local/hemelb/bin:$PATH"
conda activate gmy-tool

mkdir -p "$HOME/hemelb-first-run"
cp examples/first-run.* "$HOME/hemelb-first-run/"
cd "$HOME/hemelb-first-run"
```

Keep `first-run.xml` and `first-run.gmy` in the same folder. The default
pressure-boundary executable matches [first-run.xml](../../examples/first-run.xml),
which runs 200 timesteps and writes fields and checkpoints every 100 steps.

> [!TIP]
> Check the XML, LBM stability (`tau`), and `.gmy` file before running:
> ```sh
> hemelb-confcheck --check-geometry first-run.xml
> ```

## 2. Run the simulation

```sh
mpirun -n 2 hemelb -in first-run.xml -out results
```

> [!NOTE]
> HemeLB refuses to overwrite an existing `-out` folder. Pick a new output name
> or remove `results/` before re-running.

A successful run writes:

| File | Purpose |
| :--- | :--- |
| `results/report.txt`, `results/report.xml` | Run summary, configuration, and timings |
| `results/Extracted/whole.xtr` | Velocity (`m/s`) and pressure (`mmHg`) samples |
| `results/Extracted/whole.off` | Companion byte offsets for `whole.xtr` |
| `results/Extracted/checkpoint_100.xtr` | Double-precision fluid distributions at step 100 |
| `results/Extracted/checkpoint_200.xtr` | Double-precision fluid distributions at step 200 |
| `results/Extracted/checkpoint_.off` | Shared offset file for the checkpoint series |

## 3. Export and inspect results

### CSV export

```sh
hlb-dump-extracted-properties results/Extracted/whole.xtr whole.csv
```

Default output separates timesteps with `#` comment headers (keep those headers
to distinguish timesteps). Add `--tidy` for a standard CSV table with a leading
`timestep` column ready for pandas or spreadsheets.

### ParaView export

```sh
hlb-extracted-to-vtk results/Extracted/whole.xtr whole --step-length 0.0001
```

Open `whole.pvd` in **ParaView 5.13.3 GUI (tested)**, click **Apply**, and
select `pressure` or `velocity` (**Magnitude**) under cell data. For large
multi-timestep runs, `--format binary` or `--format xdmf` reduces file size;
see [Export for ParaView](python-tools.md#export-for-paraview).

## Next steps

- [Save and resume from a checkpoint](checkpoints.md) using the checkpoint files you just created.
- [Prepare your own STL geometry](geometry-tool.md) with `hlb-gmy-gui` or `hlb-gmy-cli`.
- [Configure outputs and boundary conditions](XmlConfiguration.md) in `first-run.xml`.
