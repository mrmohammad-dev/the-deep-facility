# Building THE DEEP FACILITY

Use **Godot 4.7.2**, standard edition (not .NET).

Pick one:

- [A. GitHub Actions](#a-github-actions): builds everything on GitHub's machines
- [B. On an Android phone](#b-on-an-android-phone): no computer needed
- [C. On a computer](#c-on-a-computer)

## A. GitHub Actions

1. Put the contents of this folder in a GitHub repository, with `project.godot` at the top level.
2. Push to `main`, or open **Actions → Build → Run workflow**.
3. When the run finishes, download from the bottom of its page:

| Artifact | Contents |
|---|---|
| `TheDeepFacility-android-debug` | Debug APK for testing on a phone |
| `TheDeepFacility-android-release` | Signed APK and AAB (only with the [signing secrets](#android-release-signing)) |
| `TheDeepFacility-windows` | `TheDeepFacility.exe` |
| `TheDeepFacility-linux` | `.tar.gz` |
| `test-log` | Full output of the automated tests |

**Updating an installed APK:** the workflow keeps its debug signing key in the Actions cache, so a
newer debug APK installs over the old one and saves are kept. GitHub drops a cache that goes unused
for 7 days; the next build then has a new key, and the old app must be uninstalled first (this
deletes its saves). For a key that never changes, set up [release signing](#android-release-signing).

The workflow runs the checker and the tests first and skips the builds if they fail. To export
anyway, use **Run workflow** and tick **Export builds even if the tests fail**.

### Uploading from a phone with Termux

GitHub's web upload does not unpack zip files, so use git. Save the zip to your Downloads folder, then:

```sh
pkg install git unzip gh
termux-setup-storage
cd ~ && unzip ~/storage/downloads/the_deep_facility_source.zip
cd the_deep_facility
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
gh auth login -s workflow
git init -b main && git add . && git commit -m "The Deep Facility"
gh repo create the-deep-facility --private --source=. --push
```

## B. On an Android phone

The official Godot editor for Android can open this project, run it and export an APK.

1. Install the **Godot 4.7.2 editor APK** ("Android - APK - Universal") from the
   [4.7.2 download page](https://godotengine.org/download/archive/4.7.2-stable/). The Play Store
   version may be newer, and this project has not been checked with anything newer than 4.7.
2. Unzip the source, then **Import** its `project.godot` in the editor.
3. Press Play to try the game.
4. To export: install the export templates (**Editor → Manage Export Templates**), then
   **Project → Export → Android → Export Project**.

To run the tests there, open `tests/test_runner.tscn` and play that scene. The results appear in
the Output panel, ending in `ALL TESTS PASSED` or a list of failures. Your saves are not touched.

An AAB needs a Gradle build, which on Android also needs the
[GABE companion app](https://godotengine.org/article/gabe-stable-release/).

## C. On a computer

Install Godot 4.7.2 and its export templates. Android builds also need JDK 17 and the Android SDK,
with both paths set in **Editor Settings → Export → Android**.

```sh
mkdir -p build/windows build/linux build/android && touch build/.gdignore
godot --headless --path . --import
godot --headless --path . res://tests/test_runner.tscn
godot --headless --path . --export-release "Windows Desktop" build/windows/TheDeepFacility.exe
godot --headless --path . --export-release "Linux" build/linux/TheDeepFacility.x86_64
godot --headless --path . --export-debug "Android" build/android/TheDeepFacility-debug.apk
godot --headless --path . --install-android-build-template \
      --export-release "Android AAB" build/android/TheDeepFacility.aab
```

The last command needs a release keystore, given through the environment variables
`GODOT_ANDROID_KEYSTORE_RELEASE_PATH`, `..._USER` and `..._PASSWORD`.

## Android release signing

Never commit a keystore or its password. Make one outside the project folder (in Termux, first
`pkg install openjdk-17`):

```sh
keytool -genkeypair -v -keystore ~/deepfacility.keystore -alias deepfacility \
        -keyalg RSA -keysize 2048 -validity 10000
base64 -w0 ~/deepfacility.keystore > ~/deepfacility.keystore.base64
```

Use the same password for the store and the key. Then add three **repository secrets**
(Settings → Secrets and variables → Actions), or from inside the repository:

```sh
gh secret set ANDROID_KEYSTORE_BASE64 < ~/deepfacility.keystore.base64
gh secret set ANDROID_KEYSTORE_USER --body deepfacility
gh secret set ANDROID_KEYSTORE_PASSWORD        # asks for the value
```

Keep a private backup of the keystore and password: app updates must be signed with the same key.

## Before publishing

- **Package name:** `org.deepfacility.game` is a placeholder. Change it in both Android presets in
  `export_presets.cfg` before the first upload to a store; it cannot be changed afterwards.
- **Version:** raise `version/code` and `version/name` in both Android presets for each release.
- **Windows:** the `.exe` is not code-signed, so SmartScreen may warn about it.
