# Packaging the standalone binaries

PyInstaller one-file builds of the GUI are written to `dist/` (ignored by git):

- `dist/cargo-cage-gui` — Linux x86-64
- `dist/cargo-cage-gui.exe` — Windows x64

Both bundle Python, tkinter, build123d, nanocct and lib3mf, so no system Python
or dependencies are needed. Each launch unpacks the bundle to a temp directory,
so startup takes a few seconds.

## Build scripts

Rebuild on the target OS, since PyInstaller does not cross-compile:

```bash
./build_linux.sh      # Linux
build_windows.bat     # Windows
```

Both scripts create or reuse the local `.venv`, install `requirements.txt` and
`pyinstaller==6.22.3` into it, and write the binary to `dist/`. `PYTHON` selects
the base interpreter (`python3` on Linux, `python` on Windows by default) only
when `.venv` has to be created. Linux needs Tk available for the chosen Python
(`tk8.6` / `python3-tk`); Windows Python installs from python.org include it.

PyInstaller runs with `--onefile` (and `--windowed` on Windows), collecting all
of `nanocct`, `build123d`, `lib3mf` and the `nanocct.libs` shared libraries.
Build intermediates and the generated spec file go under `build/`.

## GitHub Actions release workflow

Pushing a git tag runs `.github/workflows/release.yml`:

- A matrix job builds on `ubuntu-latest` with `./build_linux.sh` and on
  `windows-latest` with `build_windows.bat`, both using Python 3.13 from
  `actions/setup-python`. The Linux job installs the `tk8.6` runtime first.
- Each job uploads its binary as an artifact (`cargo-cage-gui` and
  `cargo-cage-gui.exe`).
- The `release` job downloads both artifacts and creates a draft GitHub release
  for the pushed tag with `gh release create --draft --generate-notes`, then
  uploads both files with `gh release upload --clobber`. If a release for the
  tag already exists, it uploads to it instead.

The release is created as a draft, so it has to be published in the GitHub UI
before `releases/latest` points to it. The workflow already sets `permissions:
contents: write` so the release job can create and update the draft using the
built-in `GITHUB_TOKEN`.
