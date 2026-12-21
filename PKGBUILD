pkgname=outfera-git
pkgver=1.0.r16.gd06e046
pkgrel=1
pkgdesc="A privacy-focused web browser built with PySide6 (latest Git revision)"
arch=('any')
url="https://github.com/rinkaelen62-maker/OutFera"
depends=(
  'python'
  'pyside6'
  'qt6-webchannel'
  'qt6-webengine'
  'python-keyring'
)
optdepends=(
  'python-psutil: process memory readings when /proc is unavailable'
)
provides=('outfera')
conflicts=('outfera')
source=("outfera-src::git+https://github.com/rinkaelen62-maker/OutFera.git#branch=main")
sha256sums=('SKIP')

pkgver() {
  cd "${srcdir}/outfera-src"
  local base_version
  base_version=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' backend/config.py)
  [[ -n "${base_version}" ]] || return 1
  printf '%s.r%s.g%s\n' \
    "${base_version}" \
    "$(git rev-list --count HEAD)" \
    "$(git rev-parse --short=7 HEAD)"
}

package() {
  local source_dir="${srcdir}/outfera-src"
  local app_dir="${pkgdir}/usr/lib/outfera"

  install -d "${app_dir}"
  install -Dm644 "${source_dir}/main.py" "${app_dir}/main.py"
  install -Dm644 "${source_dir}/sidebar.py" "${app_dir}/sidebar.py"
  install -Dm644 "${source_dir}/tab_tooltip.py" "${app_dir}/tab_tooltip.py"
  install -Dm644 "${source_dir}/Designer.png" "${app_dir}/Designer.png"
  install -Dm644 "${source_dir}/home.html" "${app_dir}/home.html"
  install -Dm644 "${source_dir}/history.html" "${app_dir}/history.html"
  install -Dm644 "${source_dir}/passwords.html" "${app_dir}/passwords.html"
  install -Dm644 "${source_dir}/incognito.html" "${app_dir}/incognito.html"
  install -Dm644 "${source_dir}/settings.html" "${app_dir}/settings.html"
  install -Dm644 "${source_dir}/about.html" "${app_dir}/about.html"
  cp -r "${source_dir}/backend" "${app_dir}/backend"
  cp -r "${source_dir}/outfera_ui" "${app_dir}/outfera_ui"
  cp -r "${source_dir}/wallpapers" "${app_dir}/wallpapers"

  install -d "${pkgdir}/usr/bin" "${pkgdir}/usr/share/applications"
  cat > "${pkgdir}/usr/bin/outfera" <<'EOF'
#!/bin/sh
exec /usr/bin/python /usr/lib/outfera/main.py "$@"
EOF
  chmod 755 "${pkgdir}/usr/bin/outfera"

  cat > "${pkgdir}/usr/share/applications/outfera.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=OutFera
GenericName=Web Browser
Comment=Browse the web with privacy protections
Exec=outfera
Icon=outfera
Terminal=false
StartupNotify=true
StartupWMClass=outfera
Categories=Network;WebBrowser;
Keywords=Browser;Internet;Web;
EOF
  install -Dm644 "${source_dir}/Designer.png" \
    "${pkgdir}/usr/share/pixmaps/outfera.png"
}
