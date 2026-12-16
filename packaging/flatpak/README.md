# Flatpak packaging

The manifest stages OutFera and its desktop metadata. It uses KDE runtime 6.11
and the official PySide BaseApp 6.11 for a matched PySide6/Qt WebEngine stack.
The app's remaining Python dependencies are pinned separately.

## Files

- `io.github.rinkaelen62maker.OutFera.yml` — Flatpak Builder manifest scaffold.
- `io.github.rinkaelen62maker.OutFera.desktop` — Flatpak desktop entry using
  the application ID as its icon name.
- `io.github.rinkaelen62maker.OutFera.metainfo.xml` — AppStream metadata
  scaffold for software centers.
- `requirements-flatpak.txt` — direct Python dependencies pinned to versions
  installed on the development machine.
- `python-dependencies.json` — generated pip modules with locked source URLs
  and hashes.
- `outfera.sh` — launcher installed inside the Flatpak.
- `build-install.sh` — builds and installs the Flatpak for the current user
  after the generated dependency manifest exists.
- `build-bundle.sh` — exports a local repository and creates an installable
  `OutFera.flatpak` bundle without installing the app on the build machine.
- `update-python-dependencies.sh` — regenerates the pip modules after a
  dependency or runtime update.

The PySide BaseApp branch must match the KDE runtime branch. It supplies Qt
WebEngine; do not install a second PySide6/Qt wheel set into the app.

## Build and install

Install Flatpak Builder and the KDE 6.11 SDK, then generate the dependency
module once (and whenever `requirements-flatpak.txt` changes):

```sh
./packaging/flatpak/update-python-dependencies.sh
```

Build and install for the current user:

```sh
./packaging/flatpak/build-install.sh
```

The manifest resolves its local source directory relative to its own location,
so `path: ../..` points to the repository root. The helper installs into the
current user's Flatpak installation; it does not modify the Arch `PKGBUILD` or
require administrator access.

Create a distributable bundle without installing the app locally:

```sh
./packaging/flatpak/build-bundle.sh
```

By default this writes `dist/flatpak/OutFera.flatpak` and its build repository.
Set `OUTFERA_FLATPAK_OUTPUT_DIR` to change the output location. On the target
machine, Flatpak and a remote providing the KDE 6.11 runtime and PySide BaseApp
must be available; the bundle contains the app, not those runtimes.

## Validation still needed before release

The manifest and distributable bundle have been built locally. The app entry
point, bundled assets, and PySide/Qt WebEngine imports also passed a sandbox
smoke test. Before release:

1. Launch the app in a real desktop session and confirm Qt WebEngine can find
   its helper process, resources, locales, and plugins.
2. Test browsing, GPU rendering, audio playback, downloads, and keyring save,
   read, and delete inside the sandbox.
3. Review manifest permissions against those tests; do not add a plaintext
   password fallback.
4. Install and launch the bundle with `flatpak install` and `flatpak run` on a
   target Linux system.

The app uses Qt's standard paths for profile data and the download folder.
`psutil` is included for memory readings where Linux `/proc` data is unavailable.
Password storage must continue using the desktop keyring only.
