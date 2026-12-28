#!/usr/bin/env bash
# Builds Gexix in release mode, wraps it in Gexix.app, signs it with the local
# Developer ID certificate, notarizes and staples it, and installs it to /Applications.
#   scripts/package-macos.sh            build, sign, install, publish release
#   scripts/package-macos.sh --skip-install  build, sign, publish release without local install
#   scripts/package-macos.sh --no-install   build and sign only
#   scripts/package-macos.sh --no-upload    build, sign, install without release upload
set -euo pipefail
cd "$(dirname "$0")/.."

SKIP_INSTALL=0
SKIP_UPLOAD=0
for arg in "$@"; do
    case "$arg" in
        --skip-install) SKIP_INSTALL=1 ;;
        --no-install) SKIP_INSTALL=1; SKIP_UPLOAD=1 ;;
        --no-upload) SKIP_UPLOAD=1 ;;
    esac
done

export PATH="$HOME/.blood/bin:$PATH"
VERSION="$(tr -d '[:space:]' < VERSION)"
APP="build/Gexix.app"
SIGN_ID="Developer ID Application: Peng Ge (6SUWJ2JVNM)"

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

blood build gexix.main --release -o "$APP/Contents/MacOS/Gexix"
# AppIcon.icns is produced by scripts/make-icns.sh from assets/icon.
cp assets/icon/AppIcon.icns "$APP/Contents/Resources/AppIcon.icns"
mkdir -p "$APP/Contents/Resources/fonts"
cp assets/fonts/*.ttf "$APP/Contents/Resources/fonts/"

cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key><string>en</string>
    <key>CFBundleDisplayName</key><string>Gexix</string>
    <key>CFBundleExecutable</key><string>Gexix</string>
    <key>CFBundleIconFile</key><string>AppIcon.icns</string>
    <key>CFBundleIdentifier</key><string>dev.gexix.app</string>
    <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
    <key>CFBundleName</key><string>Gexix</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>${VERSION}</string>
    <key>CFBundleVersion</key><string>${VERSION}</string>
    <key>LSMinimumSystemVersion</key><string>12.0</string>
    <key>NSHighResolutionCapable</key><true/>
    <key>NSPrincipalClass</key><string>NSApplication</string>
    <key>NSSupportsAutomaticGraphicsSwitching</key><true/>
</dict>
</plist>
PLIST

codesign --force --options runtime --timestamp --sign "$SIGN_ID" "$APP"
codesign --verify --strict --verbose=2 "$APP"

# Notarize the zipped app and staple the ticket so Gatekeeper accepts it offline.
ZIP="build/Gexix-${VERSION}.zip"
ditto -c -k --keepParent "$APP" "$ZIP"
xcrun notarytool submit "$ZIP" --keychain-profile justwrite-notary --wait --output-format json
xcrun stapler staple "$APP"
xcrun stapler validate "$APP"

# Re-create the zip after stapling so the uploaded app carries its ticket.
ditto -c -k --keepParent "$APP" "$ZIP"

if [ "$SKIP_INSTALL" -eq 0 ]; then
    rm -rf /Applications/Gexix.app
    ditto "$APP" /Applications/Gexix.app
    spctl --assess --type execute --verbose=2 /Applications/Gexix.app
    echo "installed /Applications/Gexix.app ${VERSION}"
fi

if [ "$SKIP_UPLOAD" -eq 0 ]; then
    TAG="v${VERSION}"
    if gh release view "$TAG" --repo justdoswift/Gexix >/dev/null 2>&1; then
        gh release upload "$TAG" "$ZIP" --clobber --repo justdoswift/Gexix
    else
        gh release create "$TAG" "$ZIP" --repo justdoswift/Gexix --title "Gexix ${VERSION}" --notes "Gexix ${VERSION}"
    fi
    echo "published release ${TAG}"
fi
