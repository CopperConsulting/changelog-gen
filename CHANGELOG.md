# Changelog

## [1.2.0] - 2026-12-06

### Features

- **api:** add JSON export for changelog entries (a1b2c3d)
- support --date flag for release headers (b2c3d4e)

### Bug Fixes

- **parser:** handle commit subjects without a scope (c3d4e5f)
- change default output file to CHANGELOG.md (d4e5f6a)
  - **BREAKING CHANGE**

### Performance Improvements

- avoid re-reading the log file for each group (d0e1f2a)

### Code Refactoring

- split log parsing from changelog rendering (f6a7b8c)

### Documentation

- document the fixture format in the README (e5f6a7b)

### Tests

- add fixture-based rendering test (c9d0e1f)

### Chores

- bump version to 1.2.0 (a7b8c9d)

### Other Changes

- update dependencies (b8c9d0e)
