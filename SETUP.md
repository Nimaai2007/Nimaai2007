# Setup

1. Create a **public** repo named exactly `Nimaai2007/Nimaai2007`. GitHub shows its README on your profile.
2. Add your photos to `assets/`:
   - `photo.png`  hero portrait. A transparent PNG cut-out works best, exactly like the one on your site
     (it stands in front of the scrolling name).
   - `photo2.png` optional second photo for the gold-cornered frame in the Skills panel (falls back to `photo.png`).
   If a file is missing, `build.py` tries `ritwiknimaai.vercel.app/images/image.png` and `image2.png`,
   then draws a faint silhouette placeholder.
3. `pip install -r tools/requirements.txt`, then `python tools/build.py`.
4. Commit and push `README.md`, `assets/`, `tools/`, `.github/`.
5. Repo **Actions** tab -> "Generate snake" -> **Run workflow** once. The snake only appears after the first run.
   If it fails with a permission error: Settings -> Actions -> General -> Workflow permissions -> Read and write.

## Customize
Everything (text, projects, links, ticker, FAQ, colours) is in the CONFIG block at the top of `tools/build.py`.
Rerun `python tools/build.py` after any change and commit `README.md` and `assets/`.

Colours, fonts (Barlow, Barlow Condensed, Inter) and motion were taken from your `css/style.css`.
