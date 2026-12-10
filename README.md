# Minecraft in Marathi · मराठी

**Translated by Aansh Bali.**

Aansh Bali and his mother wanted to localize Minecraft into Marathi. Marathi is his mother's mother tongue and one of Aansh's main languages. This family project brings that language to the game, with Marathi review by Aansh and his mother.

Minecraft in-game names: **Mqr1o** and **Aansh**.

## Download

[Get the Java 26.4 release](https://github.com/mqr1o/minecraft-marathi/releases/latest)

- **Standard Unicode pack:** normal Marathi text, suitable for text editing and clients with a shaping-capable renderer.
- **Readable companion:** pre-shaped static Marathi words for a visual workaround in vanilla Java. This has limitations for Marathi item search, copying, narration and dynamic/player-written text.

Both packs cover **all 8,805 language-file entries in Java 26.4**. Proper names, music credits, keyboard labels, symbols and deliberately empty entries are retained where appropriate. Install one Marathi pack at a time.

This is a community localization, not official Minecraft language support. No adoption date or Mojang endorsement is claimed.

## Install

1. Download one resource-pack ZIP from Releases. Keep it zipped.
2. In Minecraft Java 26.4, open **Options → Resource Packs → Open Pack Folder**.
3. Copy the ZIP into that folder, enable it, and apply.
4. Open **Options → Language** and choose **मराठी (भारत)**.

## Coverage and testing

- Exact coverage: 8,805 / 8,805 entries.
- 250 new entries were added for 26.4; 312 changed English entries were checked.
- Placeholders, argument positions, line breaks, escaped percentages, formatting codes and ZIP integrity pass validation.
- The 3,995-entry reviewed reference is preserved. All 3,992 surviving entries match it unchanged; three old music-credit keys were removed by Mojang.
- Both pack variants were loaded in an isolated Java 26.4 demo. The title menu, pause menu, credits menu and world HUD were visually inspected. This is a smoke test, not exhaustive verification of all screens, accessibility or multiplayer.

[Standard-font screenshot](docs/screenshots/standard-title.png) · [Readable screenshot](docs/screenshots/readable-title.png) · [Pause menu](docs/screenshots/readable-pause.png)

## Edit or contribute

Edit `source/releases/java-26.4/mr_in.json`, which contains ordinary Marathi Unicode. Please keep game keys and placeholders intact. Report corrections with the game key, suggested wording and context.

The readable pack is generated display data. Do not submit its private-use glyphs to a translation project. A production-quality solution that preserves all text behavior still needs shaping support in the client renderer.

Rebuild from your own local copy of the Java 26.4 English source:

```sh
python3 source/build_release.py source-data/en_us-26.4.json
```

The readable companion uses macOS CoreText and clang. Add `--no-readable` to build only the standard pack on another platform. The build rejects an English source with the wrong checksum. Minecraft's client and original English file are not included here.

## Credits and scope

See [CREDITS.txt](CREDITS.txt). The font is Noto Sans Devanagari under the [SIL Open Font License 1.1](source/releases/java-26.4/font/OFL.txt).

This build covers Java 26.4's bundled language file. Bedrock, Minecraft Launcher text, mods, player-written text and custom server content need separate work.

NOT AN OFFICIAL MINECRAFT PRODUCT. NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.
