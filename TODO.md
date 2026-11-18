# Noqte Publication TODO

Audit date: 2026-07-13

## Release target

Ship a stable, single-style Persian pixel font that:

- shapes modern Persian correctly, including joining, ZWNJ, ezafe, and common
  Arabic marks;
- covers printable ASCII and the characters needed for German and Spanish;
- is distributed as TTF, WOFF, and WOFF2 with consistent metadata;
- can be built and validated from a clean checkout; and
- has a versioned release archive containing the fonts, source, license,
  FONTLOG, and usage/build documentation.

The repository is already public and has beta releases. The work below targets
the first stable release, not the first public upload.

## Audit snapshot

- The SFD has 455 glyph records, of which 439 are Unicode-encoded.
- All 95 printable ASCII characters are present. Latin-1 has 73 of 96 code
  points; the stated German and Spanish letter sets appear to be present.
- Core Persian letters and both Persian and Arabic-Indic digits are present.
- FontForge 20230101 successfully generates TTF, WOFF, and WOFF2. The TTF is
  about 41 KB, WOFF 15 KB, and WOFF2 11 KB.
- The generated font contains 458 glyphs: FontForge adds `.notdef`, `.null`,
  and `nonmarkingreturn` to the source's 455 glyphs. `.notdef` is correctly at
  glyph ID zero.
- The generated font now contains `ccmp`, `fina`, `init`, `isol`, `medi`,
  and `rlig` GSUB features plus a working GPOS `mark` feature. The first
  shaping pass adds all four lam-alef pairs, U+0625 final-form handling, and
  shadda-plus-fatha composition.
- The source now has 64 anchor records. U+064B-U+0655 have zero advances and
  mark classes, and every beh/heh contextual form has above/below base anchors.
  This fixes the specimen and both ezafe spellings, but other Arabic base
  families, U+06E4, Latin combining marks, and general mark stacking still need
  coverage. There is no general `mkmk` lookup yet.
- The Arabic GSUB data contains duplicate `init` entries for 28 base glyphs.
  U+0625's previously missing final-form substitution is now present.
- Source metadata disagrees about style and version: `Weight: Medium`, OS/2
  weight 500, name-table style `Regular`, SFD version `1.000`, and repository
  tags `0.1.0-beta*`.
- Generated outlines reach `y=802` and `y=-400`, but OS/2 Windows and hhea
  metrics are `768/-256`. This can clip accents and Persian descenders. The
  source underline position is positive 128 and becomes positive 160 in the
  generated `post` table; both need visual/spec verification.
- FontForge source validation returns `0x18C04`; generated TTF validation
  returns `0x4`. The latter is self-intersection, reported on 433 of 458 glyphs,
  and is likely caused largely by the design's overlapping square components.
- The pinned audit tools are FontTools 4.63.0 with its WOFF extras, FontBakery
  1.1.0, and OpenType Sanitizer 9.2.0. FontTools fully decompiles the generated
  TTF, WOFF, and WOFF2, and OTS accepts all three formats.
- FontBakery's universal profile reports 6 FAIL, 8 WARN, 63 PASS, 46 SKIP, and
  4 INFO results for the TTF. The failures are undersized Windows metrics,
  nested components, legacy Macintosh name records, missing smart-dropout
  control, transformed components, and missing U+00A0 NO-BREAK SPACE.
- FontBakery no longer reports Arabic U+064B-U+0655 as spacing or misclassified
  marks. It still confirms the Latin mark-class/advance problems, U+06E4's
  missing mark class, the non-zero line gap, absent GPOS kerning, unreachable
  `NameMe.279.1` and `nonmarkingreturn`, and extensive overlapping path
  segments. Its OTS, FreeType rasterizer, required-tables,
  naming-recommendation, and TTX round-trip checks pass.
- FontTools finds 406 composite glyphs. Of these, 231 contain nested
  composites. Five components are transformed: `greater` rotates `less`, and
  four components in U+FDFC are scaled to 50%. These are valid enough for OTS
  but need flattening or an explicit, raster-tested exception before release.
- Rebuilding the TTF twice produced identical SHA-256 hashes in this audit.
  Reproducibility still needs to be checked in CI and for both webfont formats.
- The default `make` now builds only TTF, WOFF, and WOFF2. `make proof` renders
  the specimen directly with `hb-view`, and `make watch` uses a POSIX `cksum`
  polling loop. This removes SDL and hard-coded Linux paths from the supported
  proof workflow; the old C harness remains only as unbuilt historical code.
- No generated font has ever been tracked. Release assets must therefore be
  generated, tested, and attached deliberately.

## Reproduced CLI findings

These are baseline failures to turn into regression tests. Exact glyph IDs may
change when the source is edited, so assertions should prefer glyph names,
clusters, advances, offsets, and feature presence.

| Check | Current result | Required stable result |
| --- | --- | --- |
| `make noqte.ttf noqte.woff noqte.woff2` | Passes | Continues to pass from a clean checkout |
| `make` | Passes; builds fonts only | Preserve as the portable default build |
| `make proof` | Passes with `hb-view`; produces 1237x1285 PNG | Preserve and run in CI |
| `make watch` | POSIX polling watcher rebuilds `make proof` | Preserve on macOS and Linux |
| `make noqte.tar.gz` | Passes | Versioned archive also contains source, license, and docs |
| FontForge validation of SFD | `0x18C04` | Errors resolved or narrowly documented as intentional |
| FontForge validation of TTF | `0x4`, 420 glyphs | No accidental intersections; intentional overlap is raster-tested |
| TTF glyph zero | `.notdef`, width 374 | Preserve and assert |
| TTF lookups | Six GSUB features plus GPOS `mark` | Add remaining mark coverage and general `mkmk` |
| `hb-shape ... 'لا'` | Pass: `uniFEFB`; joined case uses `uniFEFC` | Preserve one lam-alef glyph per pair |
| `hb-shape ... 'لإ'` | Pass: `uniFEF9`; joined case uses `uniFEFA` | Preserve final hamza-below handling |
| `hb-shape ... 'بَ'` | Pass: zero-advance fatha at offset `250,250` | Extend the same behavior to all bases |
| `hb-shape ... 'بَّ'` | Pass: zero-advance `shadda_fatha` at `200,250` | Add and test the other common stacks |
| `hb-shape ... 'خانۀ خوب'` | Pass: U+06C0 selects final `uniFBA5` | Preserve precomposed ezafe shaping |
| `hb-shape ... 'خانهٔ خوب'` | Pass: U+0654 attaches at `100,550` with zero advance | Extend mark attachment beyond heh |
| TTF vertical bounds | `802/-400` vs metrics `768/-256` | Line/clipping metrics contain all intended outlines |
| Naming | UI style Regular, OS/2 weight 500/Medium | One consistent style decision everywhere |
| `fontbakery check-universal` | 6 FAIL, 8 WARN, 63 PASS | No unexplained FAIL; warnings reviewed and waived or fixed |
| OTS on TTF/WOFF/WOFF2 | All three pass | Preserve for every release artifact |
| FontTools full decompile | All three pass with `[woff]` extra | Preserve and compare critical tables across formats |
| Composite structure | 231 nested; 5 transformed components | Flatten, or document and raster-test intentional cases |
| Whitespace | U+00A0 missing | Add NBSP with the same advance as U+0020 |

FontForge validation bit meanings relevant to the current masks:

- `0x4`: self-intersecting contours;
- `0x400`/`0x800`: more points/paths than the saved `maxp` values allow; and
- `0x8000`/`0x10000`: more or more-deep component references than saved `maxp`
  values allow.

FontForge recalculates the `maxp`-related conditions while generating the TTF,
leaving only self-intersections in the generated font. Do not mechanically
remove overlap from every glyph: compare rendered output first, preserve the
pixel design, and determine whether simple/composite overlap flags or flattened
outlines are the correct representation.

## P0: Stable-release blockers

### Arabic and Persian shaping

- [x] Add the four lam-alef combinations (`لا`, `لآ`, `لأ`, `لإ`) and their
  isolated/final presentation glyphs, then substitute them through `rlig`.
  Done means each sequence shapes to one glyph in isolated and joined contexts,
  with the expected cluster and no extra advance between lam and alef.
- [x] Add U+FE88 and map the final form of U+0625 to it.
  This must work independently of the lam-alef ligature so ordinary words using
  alef with hamza below also select the final form.
- [ ] Implement real mark positioning for U+064B-U+0655: add suitable anchors
  to Arabic base/contextual glyphs, add `mark`/`mkmk` GPOS lookups, and make
  combining-mark advances zero.
  Cover every contextual form that can receive a mark, not only the nominal
  Unicode base glyph. Correct the GDEF classes as part of this work: FontBakery
  currently finds Arabic marks classified as bases and U+030B plus U+064B-
  U+0655 missing from the mark class. Use `mark` for base-to-mark and `mkmk`
  for shadda plus a vowel mark; verify both above and below marks.
  The first pass is complete for all contextual beh/heh forms and for the
  shadda-plus-fatha combination. Remaining work is the other Arabic base
  families, other common mark stacks, U+06E4, and a general `mkmk` design.
- [x] Make decomposed Persian ezafe (`ه` + U+0654) position correctly. Add
  U+06C0 if the project intends to support the precomposed spelling too.
  The acceptance section currently assumes both spellings are in scope. Remove
  U+06C0 from that section only if the README clearly documents the narrower
  decomposed-only policy.
- [ ] Fix decomposed Latin accents: zero their advances, complete missing base
  and mark anchors, and export the corresponding GPOS lookup.
  Test sequences that cannot normalize to an existing precomposed glyph, such
  as `x` + U+0301 and `o` + U+030B; precomposed `á` alone is not sufficient.
- [ ] Remove duplicate `init` substitutions and scope Arabic shaping lookups to
  the `arab` script rather than also advertising them under `latn` and `DFLT`.
- [ ] Add an automated invariant that the generated font has `.notdef` at glyph
  ID zero. FontForge currently generates it correctly with width 374.
- [ ] Review every supported Arabic joining character against Unicode joining
  behavior and verify all applicable isolated/final/initial/medial forms.
- [ ] Add U+00A0 NO-BREAK SPACE with the same advance as U+0020 SPACE.
  FontBakery treats its absence as a universal-profile failure, so this is a
  stable-release blocker rather than a post-release coverage enhancement.

### Naming, versioning, and font metadata

- [ ] Decide whether the sole face is Regular/400 or Medium/500 and make the
  family, subfamily, full name, PostScript name, style-linking bits, and OS/2
  weight agree.
- [ ] Choose the stable version (`0.1.0` or `1.0.0`) and synchronize the SFD
  version, `head.fontRevision`, name-table version string, archive name, tag,
  FONTLOG, and release title.
- [ ] Add explicit license description and license URL name-table entries; keep
  the OFL copyright and Reserved Font Name consistent across source and docs.
- [ ] Remove the seven legacy Macintosh-platform name records. FontBakery
  fails name IDs 0-6 at platform ID 1; retain complete Unicode/Windows records
  for the same required names.
- [ ] Recalculate OS/2 Unicode ranges and code-page bits from actual coverage;
  the SFD currently advertises only the Arabic Unicode-range bit.
- [ ] Set or intentionally document the OS/2 vendor ID, then review embedding,
  PANOSE, vertical metrics, underline metrics, and line gap in generated files.
- [ ] Fix clipping/line metrics using the measured outline bounds. Decide typo,
  hhea, and Windows metrics together; ensure at least `y=802` and `y=-400` fit,
  then test multi-line text rather than only increasing every value blindly.
- [ ] Move the underline below the baseline if the source value 128 and
  generated `post.underlinePosition` 160 are not intentional FontForge
  conventions; confirm the final value with rendered underlines in native
  applications.
- [ ] Replace stale auto-generated unique/name strings containing the 2022 date
  and confirm names behave consistently on Windows, macOS, Linux, and browsers.
- [ ] Decide and document the hinting strategy for a pixel font. The generated
  TTF contains `cvt `, `fpgm`, and `prep`, but FontBakery reports that `prep`
  does not enable smart dropout control. Either regenerate valid intentional
  hinting and pass the check, or remove ineffective hinting tables and verify
  rasterization at the target pixel sizes.

### Build and release packaging

- [x] Make the default build generate only TTF, WOFF, and WOFF2, and move
  specimen generation to `make proof`. Rename the output files after the
  Regular/Medium decision.
- [x] Make FontForge and `hb-view` paths configurable. The supported proof path
  now uses `hb-view` directly and no longer compiles the SDL C harness.
- [x] Make the proof image depend on the generated TTF and `specimen.txt`.
- [ ] Add `build`, `proof`, `check`, `dist`, and `clean` targets with accurate
  `.PHONY` declarations and fail-fast behavior. `build`, `proof`, and `clean`
  are present; `check` and the replacement `dist` remain.
- [x] Replace `build.sh` with a POSIX watcher. It now uses `cksum` and `sleep`,
  performs an initial proof build, and rebuilds when source inputs change.
- [ ] Add `.gitignore` entries for generated fonts, test executables, archives,
  backups, and platform/editor files.
- [ ] Make `dist` produce a versioned archive containing TTF/WOFF/WOFF2,
  `noqte.sfd`, `LICENSE`, `FONTLOG.txt`, and `README.md`. The current tar rule
  omits the source and legal/docs files and declares `noqte.png` without
  including it.
  Inspect the archive with `tar tzf` in CI and reject unexpected files or
  missing required files.
- [ ] Document exact supported FontForge/tool versions or provide a pinned
  container so release builds can be reproduced.

### Automated validation

- [ ] Add CI that performs a clean build and archive build on every push and
  pull request.
- [ ] Run FontBakery's universal profile and resolve errors; document any
  intentional pixel-font exceptions rather than silently ignoring them. The
  current baseline is 6 FAIL, 8 WARN, 63 PASS, 46 SKIP, and 4 INFO.
- [ ] Run OpenType Sanitizer and load every output with fontTools/FreeType to
  catch malformed tables and webfont conversion problems. OTS and FontTools
  currently accept TTF, WOFF, and WOFF2; make those passes automated gates.
- [ ] Run FontForge's forced validation on both SFD and generated TTF. Review
  the current `0x18C04`/`0x4` masks and classify every intersection as either
  corrected or intentional and raster-safe.
- [ ] Add HarfBuzz shaping assertions for the acceptance strings below,
  checking glyph selection, cluster order, advances, and mark offsets.
- [ ] Check font tables for consistent names/version/license, non-empty cmap,
  `.notdef` at GID 0, expected GSUB/GPOS features, and no unexpected missing
  code points.
- [ ] Check actual outline bounds against OS/2 Windows, typo, and hhea metrics
  so future glyph additions cannot silently reintroduce clipping.
- [ ] Resolve FontBakery's component failures. Flatten the 231 nested
  composites where practical. Review the rotated `greater` component and the
  four half-scale components in U+FDFC; if preserving them, add cross-renderer
  raster tests and a narrowly documented waiver.
- [ ] Build with warnings enabled and make warnings fail CI. Fix the C tool's
  missing standard headers and all resulting diagnostics if it remains.

### Manual quality assurance

- [ ] Proof every glyph and joining form at representative pixel sizes (for
  example 8, 12, 16, 24, and 48 px), including baseline, clipping, side
  bearings, and grid alignment.
- [ ] Test Persian paragraphs with punctuation, digits, marks, mixed Latin/RTL
  text, line wrapping, ZWNJ, and the lam-alef combinations.
- [ ] Test TTF installation in native apps on Windows, macOS, and Linux.
- [ ] Test WOFF and WOFF2 through `@font-face` in current Chromium, Firefox,
  and Safari, including cache refresh and fallback behavior.
- [ ] Have a fluent Persian reader review the final specimen and shaping before
  tagging the release.

### Documentation and release

- [ ] Rewrite the coverage statement as an exact supported set. Listing whole
  Unicode blocks currently suggests much broader coverage than the font has.
- [ ] Update README build prerequisites and commands to match the repaired
  build, and add installation plus webfont usage instructions.
- [ ] Reconcile the README and FONTLOG design description: README says 100-unit
  blocks and 75-unit accents; FONTLOG still says 64 and 32.
- [ ] Move known limitations into this TODO or issue tracker and update the
  README so it does not claim anchor-based positioning until GPOS is verified.
- [ ] Triage the two open GitHub issues and either incorporate them here or
  close them with a documented reason before stable release.
- [ ] Update `FONTLOG.txt` with every stable-release change and proofread README
  spelling and grammar.
- [ ] Create the stable tag from a CI-passing commit, attach the versioned
  archive and individual font files, publish checksums, and smoke-test the
  downloaded assets rather than only the local build.

## P1: Low-hanging improvements

- [ ] Add common UI/editor punctuation: U+2018, U+2013, U+2014, U+2026, and
  consider U+202F for Persian typography. U+2019 and U+201C/U+201D already
  exist.
- [ ] Decide whether complete Latin-1 is a goal. If not, publish a machine-
  readable coverage list rather than filling unrelated characters.
- [ ] Add measured Latin kerning pairs where the pixel design visibly needs
  them; kerning should be a visual decision, not a blanket release blocker.
- [ ] Rename internal helper glyphs such as `NameMe.*`, `Noqte`, and `Noqte4x`
  so source maintenance and diagnostics are understandable.
- [ ] Remove or make reachable `NameMe.279.1`; separately decide whether
  FontForge's generated `nonmarkingreturn` glyph should be retained. These are
  the two glyphs FontBakery currently reports as unreachable.
- [ ] Recalculate OS/2 `xAvgCharWidth` during metadata cleanup. FontBakery
  reports 456 versus a calculated 452; this is informational, not a blocker.
- [x] Snap accidental Arabic component offsets such as `99.96`/`399.92`,
  `-301`/`-201`, and `301` back to the documented 100-unit grid. This
  corrects visible join artifacts in beh, meem, dad, and related contextual
  forms.
- [x] Snap the accidental `602` and `703` advances on initial heh and initial
  sad to `600` and `700`. Review the separate `401` hyphen advance during
  Latin spacing work.
- [x] Replace the supported SDL proof path with deterministic, headless
  `hb-view` rendering while retaining `ttftest.c` only for historical context.
- [ ] Add `CONTRIBUTING.md` with the FontForge/build/proof workflow and explain
  how contributors should update FONTLOG.
- [ ] Add issue templates for glyph, shaping, and build bugs, requesting the
  text, Unicode code points, platform, renderer, font version, and screenshot.
- [x] Expand the release specimen to show Persian joining, lam-alef and ezafe
  failures, mark stacking, metric extremes, ASCII, German, and Spanish text.

## P2: Later work

- [ ] Decide whether to expand beyond Persian into broader Arabic-script
  languages. Do not imply complete Arabic-block coverage until that scope is
  designed and tested.
- [ ] Consider additional styles or weights only after the Regular/Medium
  naming decision and stable single-face release are complete.
- [ ] Consider deterministic binary comparison and signed release provenance.
- [ ] Consider distribution through font catalogs/package managers only after
  the upstream archive and metadata pass automated validation.

## Acceptance strings

Automated shaping tests and the final specimen should include at least:

- Persian joining: `سلام`, `فارسی`, `می‌شود`, `قافیه‌های`
- Ezafe variants: `خانهٔ خوب`, `خانۀ خوب`
- Required ligatures: `لا`, `لآ`, `لأ`, `لإ` in isolated and joined contexts
- Arabic marks: base letters with U+064B-U+0655, including stacked shadda plus
  vowel marks
- Joining controls: the same word with no control, ZWNJ, and ZWJ
- Persian and Arabic-Indic digits next to Persian punctuation and separators
- Decomposed/precomposed Latin pairs such as `á`/`a` + U+0301 and `ü`/`u` +
  U+0308
- Printable ASCII plus representative German and Spanish sentences

## Recommended order

1. Fix shaping, mark positioning, and coverage gaps.
2. Normalize naming/version/metadata and generate candidate binaries.
3. Repair the build, packaging, and CI validation pipeline.
4. Run automated and manual proofing; address all release-blocking findings.
5. Update docs/FONTLOG, reconcile open issues, and publish the stable release.

## Work packages

The estimates below are rough focused-work ranges, not deadlines. Arabic design
review can expand them.

| Package | Scope | Depends on | Rough effort | Exit evidence |
| --- | --- | --- | --- | --- |
| W1: shaping | U+0625 final form, lam-alef glyphs, `rlig`, duplicate cleanup | Style decision for new glyphs | Mostly complete; duplicate lookup cleanup remains | HarfBuzz tests for all joining/ligature cases pass |
| W2: marks | Arabic/Latin anchors, GDEF classes, `mark`, `mkmk`, ezafe | W1 contextual glyph inventory | Beh/heh and ezafe complete; broader coverage remains | Marks have zero advance, correct offsets, no collisions |
| W3: metrics and metadata | Weight/name/version/license, line and clipping metrics | Final W1/W2 outline bounds | 1-2 days | Table assertions and platform install checks pass |
| W4: build and CI | Portable targets, proof command, validators, archive | Stable generation commands | 1-3 days | Clean CI produces and validates all release assets |
| W5: proof and release | Visual review, docs, FONTLOG, issues, tag/assets | W1-W4 | 1-3 days | Downloaded release artifacts pass smoke tests |

W1 and the build-only portion of W4 can proceed in parallel. W2 must know the
final contextual glyph set, and W3 metric values must be measured after W1/W2
stop changing outline bounds.

## Verification commands

These commands document the intended local workflow. CI should wrap them in
scripts with assertions rather than relying on visual terminal inspection.

```sh
# Confirm the pinned audit toolchain.
make inspect-deps

# Generate all formats without rebuilding the proof image.
make noqte.ttf noqte.woff noqte.woff2

# Force FontForge validation. Zero is the ideal unwaived result.
fontforge -quiet -lang=py -c \
  'import fontforge; f=fontforge.open("noqte.sfd"); print(hex(f.validate(True)))'
fontforge -quiet -lang=py -c \
  'import fontforge; f=fontforge.open("noqte.ttf"); print(hex(f.validate(True)))'

# Inspect required shaping behavior.
hb-shape --direction=rtl --script=arab --language=fa noqte.ttf 'سلام'
hb-shape --direction=rtl --script=arab --language=fa noqte.ttf 'لا لآ لأ لإ'
hb-shape --direction=rtl --script=arab --language=fa noqte.ttf 'بَ بَّ'
hb-shape --direction=rtl --script=arab --language=fa noqte.ttf 'خانهٔ خوب'
hb-shape --direction=rtl --script=arab --language=fa noqte.ttf 'خانۀ خوب'

# Run the universal FontBakery profile and retain its structured report.
fontbakery check-universal --skip-network --no-progress --no-colors \
  --json /tmp/noqte-fontbakery.json noqte.ttf

# Exercise the embedded native OTS binary against every delivered format.
OTS_PYTHON="$(uv tool dir)/fontbakery/bin/python"
for font in noqte.ttf noqte.woff noqte.woff2; do
  "$OTS_PYTHON" -m ots "$font"
done

# Force FontTools to load and decompile every table in every format.
for font in noqte.ttf noqte.woff noqte.woff2; do
  ttx -e -q -f -o "/tmp/$(basename "$font").ttx" "$font"
done

# Inspect the release payload rather than trusting the dependency list.
make dist
tar tzf Noqte-VERSION.tar.gz
```

## Stable-release gate

A stable tag is allowed only when every P0 item is complete, CI passes from a
clean checkout, the downloaded release archive has been smoke-tested, and the
Persian review is recorded. P1 items may be deferred if their omission is
explicit in the published coverage/limitations; P2 items are not release
requirements.
