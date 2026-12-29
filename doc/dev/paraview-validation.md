# ParaView export validation

The bundled cylinder example was validated end-to-end (simulation →
`hlb-extracted-to-vtk` → ParaView GUI rendering) on **2 October 2026** using
**ParaView 5.13.3 (`arm64`)** on macOS. Each branch ran 200 timesteps on 2 MPI
ranks with `D3Q15`, `LBGK`, and simple bounce-back walls, using the branch's
installed Python tools.

| Branch & revision | Extraction version | PVD times (`s`) |
| :--- | :---: | :--- |
| `fix/hemelb-improvements` (`05213b9e`) | 5 | `0.01`, `0.02` |
| `feat/scalability-input-improvements` (`3ce16fa2`) | 6 | `0`, `0.01` |

## Verified checks

- **Mesh & field accuracy:** Each frame contained `2,400` voxel cells and
  `3,131` points. Automated round-trip checks confirmed every cell centre,
  pressure, and velocity value matched the source `.xtr` file.
- **ParaView GUI rendering:** Both `.pvd` collections loaded cleanly, rendered
  the cylinder in side view, exposed `pressure` and `velocity` (`Magnitude`)
  as cell data, stepped between frames via **Next Frame**, and rescaled colour
  legends accurately.

## Repeating the check

1. Run [Quick start](../user/getting-started.md).
2. Export `whole.xtr` using [Export for ParaView](../user/python-tools.md#export-for-paraview).
3. Open `whole.pvd` in ParaView, click **Apply**, switch to a side view, and
   inspect `pressure` and `velocity` (**Magnitude**) across frames (click
   **Rescale to Data Range** if reusing a session).

*Scope note:* This manual GUI check covered the bundled 2-frame cylinder
example; larger geometries, RBC fields, and other collision models were not
exercised in the GUI session.
