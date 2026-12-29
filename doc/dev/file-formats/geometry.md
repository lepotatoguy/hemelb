# HemeLB geometry file format (`.gmy`)

A `.gmy` file stores the voxelised fluid domain as an array of identically
sized cubic blocks (`block_size³` lattice sites per block). The preamble and
block headers are uncompressed **XDR** ([RFC 4506](https://datatracker.ietf.org/doc/html/rfc4506));
each non-empty block's site payload is individually compressed with
[zlib](https://zlib.net/manual.html).

In C/C++, HemeLB reads XDR via `<rpc/xdr.h>` / `XdrMemReader`; in Python,
`python-tools` uses `hlb.utils.pyxdr` (replacing `xdrlib`, removed in Python
3.13).

## Preamble (32 bytes, uncompressed)

| Order | Type | Field | Notes |
| :---: | :--- | :--- | :--- |
| 1 | `uint32` | `HemeLbMagicNumber` | `0x686c6221` (`"hlb!"`; [`Code/io/formats/formats.h`](../../../Code/io/formats/formats.h)) |
| 2 | `uint32` | `GeometryMagicNumber` | `0x676d7904` (`"gmy\x04"`; [`Code/io/formats/geometry.h`](../../../Code/io/formats/geometry.h)) |
| 3 | `uint32` | `Version` | Currently `4` |
| 4 | `uint32[3]` | `BlockCount` | Domain size in blocks: `(bx, by, bz)` |
| 5 | `uint32` | `BlockSize` | Lattice sites along one block edge (`sitesPerBlock = BlockSize³`) |
| 6 | `uint32` | `Padding` | `0` (pads preamble to 32 bytes) |

## Block headers (uncompressed)

An array of `bx * by * bz` triples, ordered with `z` varying fastest, then
`y`, then `x`:

| Order | Type | Field | Notes |
| :---: | :--- | :--- | :--- |
| 1 | `uint32` | `FluidSites` | Fluid sites in this block (`0` for solid-only blocks; `<= BlockSize³`) |
| 2 | `uint32` | `CompressedBytes` | Byte length of the zlib-compressed block payload (`0` if `FluidSites == 0`) |
| 3 | `uint32` | `UncompressedBytes` | Byte length of the uncompressed XDR site payload (`0` if `FluidSites == 0`) |

Prefix sums of `CompressedBytes` give the exact file offset of any block's
payload.

## Block data (zlib-compressed per fluid block)

- Blocks with `FluidSites == 0` store **no bytes** in the data section; parsers
  must track block indices from the block-header array.
- Within each fluid block, sites are ordered sequentially (`z` fastest, then
  `y`, then `x`) with no inter-site padding, so locating a site within a block
  requires scanning preceding sites in that block.

## Site records (inside uncompressed block data)

Each site begins with `uint32 IsFluid`:

- **`0` (solid):** record ends immediately.
- **`1` (fluid):** followed by **26 link entries** covering the 3D Moore
  neighbourhood in the order defined by
  [`Code/io/formats/geometry.cc`](../../../Code/io/formats/geometry.cc), plus
  optional wall-normal data.

### Link record (26 per fluid site)

| Code | Boundary type | Following fields |
| :---: | :--- | :--- |
| `0` | `NONE` | *(none)* |
| `1` | `WALL` | `float` distance to wall as a fraction of the lattice vector *(not lattice units)* |
| `2` | `INLET` | `uint32` 0-based index into XML `<inlets>` ([XML reference](../../user/XmlConfiguration.md)) + `float` fractional link distance |
| `3` | `OUTLET` | `uint32` 0-based index into XML `<outlets>` ([XML reference](../../user/XmlConfiguration.md)) + `float` fractional link distance |

### Wall normal (trailing each fluid site)

| Order | Type | Field | Notes |
| :---: | :--- | :--- | :--- |
| 1 | `uint32` | `HasWallNormal` | `1` if present, `0` otherwise (must be `1` whenever any link is `WALL`) |
| 2 | `float[3]` | `WallNormal` | *(Present only when `HasWallNormal == 1`)* `(nx, ny, nz)` components |

For reader validation rules and buffer limits (`64 MiB` per compressed block),
see [Reading, validating, and decomposing geometry](../geometry-reading.md).
