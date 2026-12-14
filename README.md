# Rojo Check
A dependency-free Python preflight checker for Roblox Rojo project mappings. Catch missing source paths, repeated mappings, paths outside the project root, and malformed mapping nodes before a build.

## Usage
Requires Python 3.10+. Run `python rojo_check.py default.project.json` or add `--json` for machine-readable findings. Exit status 1 means findings exist; 0 means none were detected. No source code is executed or uploaded.

## Tests
`python -m unittest discover -s tests -v`

## Scope
Experimental v0.1. This is not a full Rojo schema validator or a replacement for `rojo build`. Duplicate and external paths can be intentional; review findings accordingly. Nested project files and Rojo-specific mapping semantics are not expanded. Tested with synthetic fixtures only, not real Studio projects.

## Contributing
Report false positives with a minimal anonymized project JSON and expected behavior. Include regression tests with fixes.
