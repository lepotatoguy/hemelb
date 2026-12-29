# Complete quick-start example

This folder holds a self-contained cylinder case—from surface mesh to solver
configuration—used by the [quick-start walkthrough](../doc/user/getting-started.md).

| File | Purpose |
| :--- | :--- |
| [first-run.stl](first-run.stl) | Binary triangulated cylinder (coordinates in millimetres) |
| [first-run.pr2](first-run.pr2) | Geometry-tool profile (surface, seed, voxel size, iolets, timing) |
| [first-run.gmy](first-run.gmy) | Voxelised lattice geometry generated from the STL and profile |
| [first-run.xml](first-run.xml) | Matching version 5 XML with velocity, pressure, and checkpoint output |

## Case parameters

The STL cylinder (radius `0.5 mm`, length `4 mm`) was generated with VTK using
64 circumferential segments and 16 axial intervals so the geometry tool can
clip cleanly near the ends without interpolating across full-length triangles.

| Parameter | Value |
| :--- | :--- |
| Clipping planes | `z = -1.5 mm` and `z = +1.5 mm` (end caps lie outside the fluid segment) |
| Voxel size | `0.1 mm` |
| Time step / duration | `0.0001 s` × `200` steps |
| Inlet / outlet mean pressure | `0.01 mmHg` / `0 mmHg` |

> [!NOTE]
> These settings are chosen for a fast smoke-test example, not as a validated
> haemodynamic benchmark.

`first-run.gmy` was produced by `hlb-gmy-cli first-run.pr2`; `first-run.xml`
keeps the generated origin, voxel size, and iolets and adds `<monitoring>` and
`<properties>`.

## Regenerate from the profile (optional)

With `gmy-tool` active, run inside your copied example folder (keeping
`first-run.pr2` and `first-run.stl` together):

```sh
hlb-gmy-cli first-run.pr2
hlb-gmy-selfconsistent first-run.gmy
```

This overwrites `first-run.gmy` and writes `generated.xml` with the newly
computed origin and voxel size. Copy the `<properties>` section from
`first-run.xml` into `generated.xml` to enable field output, as shown in
[Regenerate the case from STL](../doc/user/geometry-tool.md#regenerate-the-case-from-stl-optional).
