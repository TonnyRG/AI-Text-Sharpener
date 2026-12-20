# Contributing to AI Text Sharpener Studio

Good first contributions include a small reproducible OCR case, clearer installation steps or an export regression test. [Open an issue](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose) in English or Chinese. Remove personal details from any examples.

## Run Studio on Linux

Start with the [system requirements](README.en.md#quick-start). Install Node.js for browser logic tests. The default Studio uses RapidOCR. Only the [legacy workflow](docs/legacy-workflow.md) needs the optional PaddleOCR dependencies.

```bash
git clone https://github.com/<your-fork>/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m ai_text_sharpener.studio
```

## Check your changes

```bash
python -m pytest -q -rs
node --check src/ai_text_sharpener/web/app.js
node --test tests/*.test.cjs
```

See the [CI setup](.github/workflows/tests.yml) for fonts and slide rendering tools. Some tests skip when optional sample files or fonts are missing.

For a manual check, import the [public cover](docs/images/dna-cover.png), change its course label, export an editable PPTX and open it in a presentation editor. Verify that the new label is editable and the old one is gone. Keep exported decks, private workspaces and installed fonts out of Git.

## Where to start

| Area | Under `src/ai_text_sharpener/` |
| --- | --- |
| Local server, OCR and job queue | `studio.py` |
| Browser editor | `web/` |
| Font matching and background repair | `typography.py`, `fidelity.py` |
| Project storage, import and export | `studio_project.py` |
| Editable and outlined PowerPoint export | `ppt_text.py`, `ppt_vectors.py` |

## Conventions

- **Preserve existing Studio workspaces and legacy review JSON.** All `EditableRegion` fields have defaults; new fields go via `data.get(...)` in `from_dict`.
- **No new render-side dependencies without discussion.** resvg-py is the rasterizer; switching would touch the whole pipeline.
- **Editor features should mirror PowerPoint / Figma where possible.** The project's design direction is "feels like PPT, but for AI image text fixup." Avoid bespoke gestures.
- **Tests first for non-trivial logic.** The fonts / pipeline / review modules have unit tests; mirror that for new code.

## Pull requests

1. Fork and branch off `main`.
2. Keep PRs focused — one feature or fix per PR.
3. Run the checks above and report any skips.
4. If your change is user-visible (new button, new endpoint, new CLI flag), update both READMEs or the relevant section of the user guide.

## Reporting bugs

Open an issue with:
- OS + Python version
- Steps to reproduce
- Input image / review JSON (or a redacted minimal example) if relevant
- Tail of the editor console output

## License

By contributing, you agree your contributions are licensed under Apache 2.0 (see [LICENSE](LICENSE)).
