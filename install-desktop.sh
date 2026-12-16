#!/bin/sh
set -eu

SOURCE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DATA_HOME=${XDG_DATA_HOME:-"$HOME/.local/share"}
APP_DIR="$DATA_HOME/outfera"
BIN_DIR="$HOME/.local/bin"
APPLICATIONS_DIR="$DATA_HOME/applications"

mkdir -p "$APP_DIR" "$BIN_DIR" "$APPLICATIONS_DIR"
install -m 644 "$SOURCE_DIR/main.py" "$APP_DIR/main.py"
install -m 644 "$SOURCE_DIR/sidebar.py" "$APP_DIR/sidebar.py"
install -m 644 "$SOURCE_DIR/tab_tooltip.py" "$APP_DIR/tab_tooltip.py"
install -m 644 "$SOURCE_DIR/Designer.png" "$APP_DIR/Designer.png"
install -m 644 "$SOURCE_DIR/home.html" "$APP_DIR/home.html"
install -m 644 "$SOURCE_DIR/history.html" "$APP_DIR/history.html"
install -m 644 "$SOURCE_DIR/passwords.html" "$APP_DIR/passwords.html"
install -m 644 "$SOURCE_DIR/incognito.html" "$APP_DIR/incognito.html"
install -m 644 "$SOURCE_DIR/settings.html" "$APP_DIR/settings.html"
mkdir -p "$APP_DIR/backend"
cp -R "$SOURCE_DIR/backend/." "$APP_DIR/backend/"
mkdir -p "$APP_DIR/outfera_ui"
cp -R "$SOURCE_DIR/outfera_ui/." "$APP_DIR/outfera_ui/"
mkdir -p "$APP_DIR/wallpapers"
cp -R "$SOURCE_DIR/wallpapers/." "$APP_DIR/wallpapers/"

cat > "$BIN_DIR/outfera" <<EOF
#!/bin/sh
exec python3 "$APP_DIR/main.py" "\$@"
EOF
chmod 755 "$BIN_DIR/outfera"

EXEC_PATH=$(printf '%s' "$BIN_DIR/outfera" | sed 's/\\/\\\\/g; s/"/\\"/g')
ICON_PATH=$(printf '%s' "$APP_DIR/Designer.png" | sed 's/\\/\\\\/g; s/"/\\"/g')
cat > "$APPLICATIONS_DIR/outfera.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=OutFera
GenericName=Web Browser
Comment=Browse the web with privacy protections
Exec="$EXEC_PATH"
Icon=$ICON_PATH
Terminal=false
StartupNotify=true
StartupWMClass=outfera
Categories=Network;WebBrowser;
Keywords=Browser;Internet;Web;
EOF
chmod 755 "$APPLICATIONS_DIR/outfera.desktop"

printf 'OutFera installed. Open it from your applications menu or run %s\n' "$BIN_DIR/outfera"
