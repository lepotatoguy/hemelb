# Extracted property files (`.xtr`)

HemeLB writes `<propertyoutput>` fields and `<checkpoint>` distributions (see
[XML configuration](../../user/XmlConfiguration.md)) to binary `.xtr` files
under `<out>/Extracted/`.

For everyday analysis, use `hlb-dump-extracted-properties`,
`hlb-extracted-to-vtk`, or `hlb.parsers.extraction.ExtractedProperty` (see
[Python tools](../../user/python-tools.md)).

## Encoding

All fields use big-endian **XDR** ([RFC 4506](https://datatracker.ietf.org/doc/html/rfc4506)):
- `uint32` / `int32` / `float`: 4 bytes
- `uint64` / `int64` / `double`: 8 bytes
- `XDR string`: `uint32` byte length followed by raw bytes, zero-padded to a
  4-byte boundary

## Main header (60 bytes)

| Order | Type | Field | Notes |
| :---: | :--- | :--- | :--- |
| 1 | `uint32` | `HemeLbMagicNumber` | `0x686c6221` (`"hlb!"`) |
| 2 | `uint32` | `ExtractionMagicNumber` | `0x78747204` (`"xtr\x04"`) |
| 3 | `uint32` | `Version` | `5` on this branch (Python reader accepts `4` and `5`) |
| 4 | `double` | `VoxelSize` | Lattice spacing in metres |
| 5 | `double[3]` | `Origin` | `(x, y, z)` origin in metres |
| 6 | `uint64` | `SiteCount` | Total number of sites per timestep |
| 7 | `uint32` | `FieldCount` | Number of entries in the field header |
| 8 | `uint32` | `FieldHeaderLength` | Byte length of the field header that follows |

Native checkpoint loading expects **version 5**, a single double-precision
`distributions` field, and zero field offsets (see
[Checkpoint workflow](../../user/checkpoints.md)).

## Field header (`FieldCount` entries)

| Order | Type | Field | Notes |
| :---: | :--- | :--- | :--- |
| 1 | `XDR string` | `Name` | Field name (from XML `name` or `type`) |
| 2 | `uint32` | `NumberOfComponents` | Values per site (e.g. `1` scalar, `3` vector) |
| 3 | `uint32` | `TypeCode` | Data type enum (table below) |
| 4 | `uint32` | `OffsetCount` | Must be `0`, `1` (scalar broadcast), or `NumberOfComponents` |
| 5 | `type[OffsetCount]` | `Offsets` | Constant offset(s) subtracted prior to writing, stored as `TypeCode` |

### Field data type codes

Defined in [`Code/io/formats/extraction.h`](../../../Code/io/formats/extraction.h):

| Code | Type |
| :---: | :--- |
| `0` | `FLOAT` (32-bit IEEE 754) |
| `1` | `DOUBLE` (64-bit IEEE 754) |
| `2` | `INT32` |
| `3` | `UINT32` |
| `4` | `INT64` |
| `5` | `UINT64` |

## Data section

One record per saved timestep:

| Order | Type | Field | Notes |
| :---: | :--- | :--- | :--- |
| 1 | `uint64` | `Timestep` | Lattice timestep number (written first by rank 0) |
| 2 | `SiteRecord[SiteCount]` | `Sites` | For each site: `uint32[3]` integer grid coordinates, followed by each field's `NumberOfComponents` values stored as `TypeCode` with its offset subtracted |

## Physical units

- Physical coordinates (`m`): `origin + voxel_size * grid`
- This branch writes velocity in `m/s`, pressure in `mmHg` (stored minus
  `reference_pressure`; restored by the Python reader using the field header
  offset), and stress/traction in `Pa`.
- Unit strings are not embedded in `.xtr` files, so readers must match the
  writer's branch conventions.

## Companion offset files

Each `.xtr` series has a companion `.off` file recording rank byte offsets;
see [Offset files](offset.md).

## Format version history

| Version | Summary |
| :---: | :--- |
| **5** | Typed fields (`TypeCode`) for double-precision checkpoints and configurable field offsets |
| **4** | 32-bit floats plus a constant offset per field in the header; companion `.off` files introduced |
| **3** | 64-bit doubles only |
