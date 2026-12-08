# Code Talk

**Create a personal symbol language. Encode it. Share its layout.**

Code Talk is an Android-first, responsive Flet application for building custom character-substitution layouts. Define how individual characters map to other Unicode characters, then use a layout to encode and decode text.

> Code Talk is a personal substitution tool. It is not cryptographic encryption and must not be used to protect sensitive information.

## Features

- **Encode and decode:** convert text using the currently active layout.
- **Multiple layouts:** create, edit, activate, duplicate, delete, import, and export layouts.
- **Custom Unicode mappings:** use Latin, Persian, Arabic, Chinese, Cyrillic, and symbol characters.
- **Single-character substitutions:** each source and replacement is one Unicode grapheme cluster.
- **Unambiguous reverse mapping:** replacement values must be unique within a layout.
- **Local persistence:** layouts are stored on the device.
- **JSON sharing:** export a layout and send it to another Code Talk user.
- **Persian support:** Vazirmatn font support and right-aligned text fields on the Home screen.
- **Responsive UI:** compact screens stack the Encode and Decode panels; wider screens show them side by side.
- **Lightweight motion:** subtle transitions and card animations.

## Screens

- **Home:** Encode and Decode panels using the active layout.
- **Layouts:** create and manage saved layouts.
- **Create / Edit Layout:** define source-to-replacement character pairs.

## Requirements

- Python 3.10 or newer
- Flet 0.28.x
- `regex`

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate          # Linux / macOS
# .venv\Scripts\activate           # Windows

pip install -r requirements.txt
```

## Run on desktop

From the project directory:

```bash
python main.py
```

The app stores data in:

```text
~/.code_talk/layouts.json
```

If an older `~/.cipher_layout/layouts.json` file exists, the storage module can migrate it to the new location.

## Persian font

Code Talk looks for the Vazirmatn font at:

```text
assets/fonts/Vazirmatn-Regular.ttf
```

The font file is not bundled in this repository. You can install it system-wide or copy the regular TTF file into that path. On Arch Linux, one option is:

```bash
yay -S vazirmatn-fonts
```

Then copy the installed `Vazirmatn-Regular.ttf` into `assets/fonts/`.

If the font is not present, the application still runs, but Persian glyph appearance depends on the system fallback font.

## Build for Android

The project is designed with Android-sized screens in mind. Flet's Android build tooling requires the Flutter / Android build toolchain.

Install Flet's build command:

```bash
pip install "flet[all]>=0.28.3,<0.29"
```

Then, from the project directory:

```bash
flet build apk
```

For a Play Store / release build, follow the Flet Android deployment documentation for signing, package ID, app permissions, and release configuration. Test the generated APK on a real Android device, especially the file import/export flows.

### Android file access note

Android file selection and saving behavior differs from desktop platforms. Verify JSON import and export on the target Android version. The current native file-picker integration is platform-dependent; a production Android release may need Android-specific picker/download handling depending on the Flet version and deployment mode.

## JSON layout format

A layout export looks like this:

```json
{
  "format": "code-talk-layout",
  "version": 1,
  "name": "My Language",
  "created_at": "2026-12-08T10:00:00+00:00",
  "mapping": {
    "A": "﷼",
    "B": "ش",
    "C": "中"
  }
}
```

Importing a layout creates a new saved layout; it does not overwrite the existing layouts.

## Character rules

- Every source key must be one Unicode grapheme cluster.
- Every replacement value must also be one Unicode grapheme cluster.
- Replacement values must be unique so that decoding is deterministic.
- Characters without a mapping are preserved as-is.
- English lowercase input is matched against uppercase English keys by the current core engine. Decoding returns the source key exactly as stored in the layout.
- Combining marks and multi-code-point graphemes are treated as a single visible character by the Unicode grapheme splitter.

## Security

Code Talk uses a substitution mapping. Anyone who obtains the JSON layout can read the mapping, and simple substitution can often be analyzed from the text itself. Do not use Code Talk for passwords, private credentials, financial information, or other sensitive data.

## Project structure

```text
code_talk/
├── main.py
├── cipher_app/
│   ├── core.py
│   └── storage.py
├── assets/
│   ├── images/
│   │   └── code_talk_logo.png
│   └── fonts/
├── README.md
├── README.fa.md
├── requirements.txt
└── icon.png
```

## License

Choose and add a license before publishing or distributing the project. The included logo artwork should be reviewed under the project's chosen distribution terms.
