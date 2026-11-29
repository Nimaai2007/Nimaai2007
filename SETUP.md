# Setup

1. Create a **public** repo named exactly `Nimaai2007/Nimaai2007`. GitHub shows its README on your profile.
2. Add your photos to `assets/`:
   - `photo.png`  hero portrait. A transparent PNG cut-out works best, exactly like the one on your site
     (it stands in front of the scrolling name).
      If a file is missing, `build.py` tries `ritwiknimaai.vercel.app/images/image.png`,
   then draws an "RN" monogram.
3. `pip install -r tools/requirements.txt`, then `python tools/build.py`.
4. Commit and push `README.md`, `assets/`, `tools/`, `.github/`.
5. Repo **Actions** tab -> "Generate profile graphics" -> **Run workflow** once. The snake and the analytics cards only appear
   after the first run (it also runs on every push to `main`, then every 12 hours).
   If it fails with a permission error: Settings -> Actions -> General -> Workflow permissions -> Read and write.

## Customize
Text, projects, links, tools and colours are in the CONFIG block at the top of `tools/build.py`.
Rerun `python tools/build.py` after any change and commit `README.md` and `assets/`.

Colours and motion follow the portfolio `css/style.css`.

## Analytics
`tools/stats.py` reads your public GitHub data inside the workflow. To check the layout locally with
made-up numbers: `python tools/stats.py preview --sample` (do not publish those files).

Brand logos in `tools/icons.json` come from Simple Icons (CC0); the brands keep their trademarks.
