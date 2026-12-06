# Changelog

## 3.6.3

### Fixed

- `CSVReader.read_csv` ([#23](https://github.com/Spello-Consulting/sc-foundation/issues/23)): `datetime` columns
  were given the machine's *current* fixed UTC offset, so a winter row read during daylight saving came back with
  the summer offset (e.g. `2026-09-07 00:00:00+11:00` instead of `+10:00`). Anything converting those values
  (`astimezone()`, UTC/epoch conversion, comparison with aware datetimes) was an hour out across the DST boundary.
  Datetimes with no offset in the file are now attached to the local IANA zone (a `ZoneInfo`), so the offset is
  worked out per date. An offset written in the file (a `%z` format, or an ISO string with an offset) is kept as is.
  Datetimes remain timezone-aware, so existing comparisons with `DateHelper.now()` still work.
- `CSVReader.trim_csv_data`: the `max_days` / integer `minimum` cutoff for `datetime` columns is now calculated in
  the local IANA zone rather than a fixed offset.

### Added

- `DateHelper.get_local_zoneinfo()`: returns the local timezone as a real `ZoneInfo` (from `TZ`, or the
  `/etc/localtime` symlink), falling back to `get_local_timezone()` if the zone name can't be determined.
  `DateHelper.get_local_timezone()` and `DateHelper.extract()` are unchanged and still use a fixed offset.

## 3.6.2

### Fixed

- `JSONEncoder`: the `RuntimeError`s raised by `ready_dict_for_json`, `serialise_to_json`,
  `deserialise_from_json`, `save_to_file` and `read_from_file` now carry a message with the original
  error type and text (and the file path where there is one). Previously `str(e)` was empty.
- `JSONEncoder.save_to_file` now writes through a unique temp file in the target directory
  (`tempfile.mkstemp`) instead of a fixed `<name>.tmp`. Concurrent saves to the same path no longer
  collide or risk installing a corrupt file; the temp file is removed on failure. The target's existing
  file mode is preserved (new files are created as `0644`). Last writer still wins, so callers that need
  ordering must still lock.
