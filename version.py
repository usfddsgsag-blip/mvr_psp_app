"""Central place for app identity and update settings.

Edit APP_VERSION when you publish a new release.
"""

# Display name for window/title etc.
APP_TITLE = "MVR / PSP Check"

# Base name used for your built .exe (without extension).
# This MUST match the asset name pattern you upload to GitHub Releases:
#   {APP_EXE_NAME}-{version}.exe
# Example:
#   MVR_PSP_Check-1.0.1.exe
APP_EXE_NAME = "MVR_PSP_Check"

# Current app version (SemVer: X.Y.Z)
APP_VERSION = "1.0.0"

# GitHub repo that hosts releases
GITHUB_OWNER = "usfddsgsag-blip"
GITHUB_REPO = "mvr_psp_app"

# Name of the updater binary you ship next to the main exe
UPDATER_EXE_NAME = "Updater.exe"
