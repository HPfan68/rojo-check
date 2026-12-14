# Rojo Check

A dependency-free Python preflight checker for Roblox Rojo project configurations. Catch common mapping mistakes before running a build. This is an independent tool, not affiliated with Rojo or Roblox.

## Quick start

Requires Python 3.9 or newer. From the repository root:

```sh
python3 rojo_check.py examples/default.project.json
python3 rojo_check.py default.project.json --strict
python3 rojo_check.py game.project.json tools.project.json --json
```

On Windows, use `py` or `python` instead of `python3`. Optional installation from source: `python -m pip install .` then run `rojo-check --help`. Installation requires setuptools; the runtime has no third-party dependencies.

## Checks

Errors: unreadable or malformed JSON, duplicate JSON keys, missing tree, malformed nodes, invalid common metadata types, invalid paths, missing required mappings and excessive tree depth. Optional mappings using `{"optional":"path"}` may be absent. Warnings: duplicate existing mappings, paths outside the project directory and potentially nonportable path syntax. These warnings are not necessarily Rojo errors.

Paths are resolved relative to each project file. Unknown `$` metadata and project fields generate warnings. Common project metadata types are checked. Required path objects are accepted by the checker; upstream compatibility is pending engine testing. JSON output is an array of reports, each with `project` and `findings`; findings have `code`, `node`, `message`, and `severity`. Node paths use JSON Pointer escaping. Exit status 0 means no errors; 1 means errors (or warnings with `--strict`); argparse uses 2 for invalid arguments.

## Continuous integration

The included GitHub Actions workflow runs the tests on Linux, macOS and Windows with Python 3.9 and 3.13. To check your own project in CI, run `python rojo_check.py default.project.json --strict` after checking out the source and the checker.

## Testing

```sh
python -m unittest discover -s tests -v
```

See TEST_RESULTS.txt for the local test run. The cross-platform workflow is provided but has not yet run on GitHub.

## Scope and limitations

Static checks only: no source execution, no automatic file changes, no Roblox API or Luau validation, no nested project expansion, no full Rojo schema validation, and no guarantee of successful Rojo builds. The actual Rojo executable and real-world repositories have not been tested. Run `rojo build` separately. No existing adoption is claimed. Version 1.1.0 is a release candidate pending integration testing. The optional `--build` flag invokes an installed Rojo executable for place projects, with temporary output and a 60-second timeout. The workflow attempts to install pinned Rojo through Rokit; it has not been executed here. Engine unit tests use mocks. JSONC and nested project expansion are not supported by static checks.

## Contributing

See CONTRIBUTING.md. MIT licensed; see LICENSE.
