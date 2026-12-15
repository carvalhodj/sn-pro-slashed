# SN Pro Slashed

> **SN Pro Slashed is an unofficial fork of [SN Pro](https://github.com/supernotes/sn-pro) with a slashed zero (`0`).** Every zero in the family has a diagonal slash inside the oval, so it can't be confused with the letter `O`. Nothing else in the design has changed. The fonts are named **SN Pro Slashed**, so they can be installed alongside the official SN Pro. This fork is not affiliated with or endorsed by Supernotes or the original authors. For the official fonts, see the [upstream repository](https://github.com/supernotes/sn-pro).

SN Pro is a friendly sans serif typeface optimized for use with Markdown. It is based on Nunito by Vernon Adams, and each character has been re-worked to improve readability and usability within a Markdown context. Originally designed by and for Supernotes.

[Visit the official website](https://supernotes.app/open-source/sn-pro/) for information about the design process and the original authors' sponsors. Note that the downloads there are the official fonts, without the slashed zero.

## What's different in this fork

The zero is slashed by default. You don't need to turn on any OpenType feature. The slash is drawn separately for each master, so its weight scales with the font from ExtraLight to Black, and it leans with the italic.

These glyphs are affected:

| Glyph | Example |
| ----- | ------- |
| Default zero | `0` |
| Tabular and oldstyle zeros (`tnum`, `onum`) | `0` |
| Fraction numerator and denominator (`frac`) | `1/0` |
| Superior and inferior | `⁰` `₀` |
| Circled zero | `⓪` |

The family is renamed to **SN Pro Slashed**. PostScript names and file names use `SNProSlashed`, for example `SNProSlashed-Regular`. Everything else is unchanged from upstream: outlines, metrics, kerning, OpenType features and TrueType hinting. The binaries in `fonts/` are the original upstream exports with only the zero glyphs and the naming changed.

![snProChangelog](https://github.com/supernotes/sn-pro/assets/16340510/a6315ad0-65ea-43eb-9268-16ef6f512f8c)

## Formats

### Static

This repository includes `.otf` (`fonts/otf`), hinted `.ttf` (`fonts/ttf`) and `.woff2` (`fonts/webfonts`) formats, with eight weights from ExtraLight to Black, each in upright and italic. The included weights are:

| Weight Name | Value |
| ----------- | ----- |
| ExtraLight  | 200   |
| Light       | 300   |
| Regular     | 400   |
| Medium      | 500   |
| SemiBold    | 600   |
| Bold        | 700   |
| ExtraBold   | 800   |
| Black       | 900   |

### Variable

Two variable fonts (weight axis 200–900) are in `fonts/variable`:

- `SNProSlashed[wght].ttf`: all weights, upright
- `SNProSlashed-Italic[wght].ttf`: all weights, italic

`fonts/webfonts/SNProSlashed[ital,wght].woff2` is the `.woff2` version of the **italic** variable font, despite its name. This comes from the upstream export. There is no upright variable `.woff2` in this repository.

If you'd like to include them in css please follow the following guidelines. This allows support for all weights and italics in almost all major browsers:

```css
@font-face {
  font-family: "SN Pro Slashed";
  src: url(${SNProWOFF2Regular}) format("woff2-variations");
  font-weight: 200 900;
  font-style: normal;
}
@font-face {
  font-family: "SN Pro Slashed";
  src: url(${SNProWOFF2Italic}) format("woff2-variations");
  font-weight: 200 900;
  font-style: italic;
}
```

**Note:** Upstream's combined `SNPro-Variable` variable font (not included here) is no longer recommended on the web due to [incompatibilities with italics across browsers](https://arrowtype.github.io/vf-slnt-test/) (mainly WebKit / Safari as of 17th September 2024).

## Installation (Linux)

[`scripts/install-fonts.sh`](scripts/install-fonts.sh) replaces a system-wide SN Pro install with SN Pro Slashed from this repository:

```sh
scripts/install-fonts.sh --dry-run   # preview what it will do
scripts/install-fonts.sh             # install
```

It does four things:

1. Backs up the existing install directory to `~/SNPro-backup-<timestamp>.tar.gz`.
2. Removes the old files from that directory.
3. Installs every font in `fonts/` (otf, ttf, variable ttf and woff2) together with `OFL.txt`.
4. Rebuilds the fontconfig cache.

The default install directory is `/usr/share/fonts/SNPro`. Set `FONT_DIR` to use a different one, such as `FONT_DIR=~/.local/share/fonts/SNPro` for a per-user install. Set `BACKUP_DIR` to change where the backup goes. The script uses `sudo` only when it can't write to the install directory.

If your existing install comes from the official website download, its weights are named Thin, Book and Heavy, and it ships a combined upright and italic variable font. Those files are replaced by this repository's set (ExtraLight to Black, with separate upright and italic variable fonts). Because the family name changes, apps and configs that refer to "SN Pro" (or to a style such as "SN Pro Book") need to be switched to "SN Pro Slashed".

The official SN Pro and SN Pro Slashed have different family names, so they don't conflict. To keep the official fonts installed, point `FONT_DIR` at a new directory, such as `FONT_DIR=/usr/share/fonts/SNProSlashed`. The script then leaves the old install alone.

## Ligatures

Currently the following ligatures are supported:

```js
->    →
-->   ⟶
<-    ←
<--   ⟵
<!--  <!--
<=    ≥
>=    ≤
=>    ⇒
==>   ⟹
<==   ⟸
<->   ↔
<-->  ⟷
<=>   ⇔
<==>  ⟺
!=    ≠
✓✓    ✓✓
```

Please make sure ligatures are active within your editor / css. Circled numbers [are not currently present in the ligature spec](https://github.com/supernotes/sn-pro/issues/5#issuecomment-1967209090).

## Stylistic Sets

### Markdown Marks (ss01)

While the typeface as a whole has been designed with Markdown in mind, enabling this stylistic set specifically modifies asterisks and graves to be larger and bolder while editing Markdown.

## Rebuilding the slashed zero

The slash was added with two scripts in [`scripts/`](scripts/):

- [`add_slash.py`](scripts/add_slash.py) adds the slash contour to `zero`, `zero.tosf` and `zero.dnom` in every master of `sources/SNPro.glyphspackage`. The other zero glyphs are built from these as components, so they update automatically. To change the slash thickness, edit `STEM_RATIO` and `COUNTER_RATIO` in the script. Requires `openstep-plist`.

  ```sh
  python scripts/add_slash.py sources/SNPro.glyphspackage/glyphs
  ```

  Run this on the original (unslashed) source only. Running it again adds a second slash.

- [`patch_binaries.py`](scripts/patch_binaries.py) copies the new zero glyphs from a [fontmake](https://github.com/googlefonts/fontmake) build into the existing binaries in `fonts/` and leaves everything else untouched. Static TTFs are re-hinted with the project's original ttfautohint options. The script checks that all other glyphs and tables are unchanged. Requires `fontmake`, `fonttools`, `ttfautohint-py` and `brotli`.

  ```sh
  # build from a copy of the source, outside the repository
  fontmake -g SNPro.glyphspackage -o variable --output-dir <build>/out/var
  fontmake -g SNPro.glyphspackage -o ttf otf -i --output-dir <build>/out/static
  python scripts/patch_binaries.py <repo> <build> <python-with-ttfautohint>
  ```

- [`rename_family.py`](scripts/rename_family.py) renames the family inside the binaries from "SN Pro" to "SN Pro Slashed" and renames the files to match. It changes only the family, full, PostScript and unique-ID names (and the CFF names), and leaves the copyright, license and designer records alone. The source (`fontinfo.plist`) already uses the new name, so fontmake builds come out as SN Pro Slashed. Run it after patching fresh upstream binaries. It's safe to run more than once.

  ```sh
  python scripts/rename_family.py fonts
  ```

## License

This fork is licensed under the [SIL Open Font License, Version 1.1](OFL.txt), the same license as the original. The OFL requires modified versions to be distributed under the same license. The original SN Pro declares no Reserved Font Name, so the name could legally have been kept. The fork is renamed to "SN Pro Slashed" anyway, so it's clearly distinguishable from the official fonts and can be installed alongside them. The original copyright notice is kept, as the OFL requires.

## Credits & Links

SN Pro is designed by [Tobias Whetton](https://tobias.so/) at [Supernotes](https://supernotes.app). Based on [Nunito](https://github.com/googlefonts/nunito) by Vernon Adams.

Slashed zero modifications in this fork are by its maintainer. Upstream repository: [supernotes/sn-pro](https://github.com/supernotes/sn-pro).
