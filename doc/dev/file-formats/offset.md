# Offset files (`.off`)

Every extraction or checkpoint series (`name.xtr`) writes a companion `.off`
file recording the byte range written by each MPI rank. The checkpoint loader
uses this file to locate each timestep record even when restarting on a
different number of MPI ranks; see [Checkpoint restart](../checkpoint-restart.md).

All fields are big-endian XDR.

## Header (16 bytes)

| Order | Type | Field | Notes |
| :---: | :--- | :--- | :--- |
| 1 | `uint32` | `HemeLbMagicNumber` | `0x686c6221` (`"hlb!"`) |
| 2 | `uint32` | `OffsetMagicNumber` | `0x6f666604` (`"off\x04"`) |
| 3 | `uint32` | `OffsetVersionNumber` | Currently `1` |
| 4 | `int32` | `RankCount` | Signed because MPI defines rank counts as `int` |

## Body

An array of `RankCount + 1` values encoded as `uint64`:

- `data[r]` is the starting byte offset in the `.xtr` file for rank `r`'s
  contiguous chunk of the first timestep record.
- `data[RankCount]` is the one-past-the-end byte offset of that record.

### Record stride & shared filenames

- Total byte length of one complete timestep record (including its leading
  8-byte timestep number) is `data[RankCount] - data[0]`. Subsequent timesteps
  in a multi-timestep `.xtr` file repeat with the same stride.
- For single-timestep filename patterns containing `%d`, HemeLB strips `%d` to
  form the shared offset filename (for example, `checkpoint_%d.xtr` pairs with
  `checkpoint_.off`).
