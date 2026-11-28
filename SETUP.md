# Setup (5 minutes)

1. Create a **public** repo named exactly `Nimaai2007/Nimaai2007` (GitHub shows its README on your profile).
2. Add your photo: save it as `assets/photo.png` (or `.jpg`).
   Without it, `build.py` tries https://ritwiknimaai.vercel.app/images/image.png, then falls back to an "RN" monogram.
3. `pip install pillow` (optional, crops and shrinks the photo), then run `python tools/build.py`.
4. Push everything: `README.md`, `assets/`, `tools/`, `.github/`.
5. Repo **Actions** tab -> "Generate snake" -> **Run workflow** (once). The snake only appears after this first run.
6. Optional: Settings -> Actions -> General -> Workflow permissions -> **Read and write**, if the snake job fails with a permission error.

## Customize
Everything lives in the CONFIG block at the top of `tools/build.py`: text, projects, links, stack, colours
(`THEMES[...]["accent"]` retints the whole profile). Run `python tools/build.py` after any change and commit.
