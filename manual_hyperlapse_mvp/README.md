# Manual Hyperlapse - MVP

This is a minimal Flask app MVP that accepts a sequence of images (DNG/JPG/PNG), excludes frames that are out-of-focus or very shaky, applies simple raw/photo enhancements, and exports a hyperlapse video (MP4).

## How it works (MVP)
- Upload multiple images via the web form.
- Each image is loaded (DNG via rawpy supported).
- Focus is estimated using the variance of Laplacian (higher = sharper).
- Motion between consecutive frames is estimated using ORB feature matching median displacement.
- Filters are applied using thresholds; a basic enhancement pipeline adjusts contrast and denoises.
- The output video is created using imageio.

## Run locally
1. Create a virtualenv and install dependencies:
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
2. Run the app:
```bash
python app.py
```
3. Open http://127.0.0.1:5000

## Notes / Caveats
- This is an MVP. Processing many RAW files will require RAM and CPU.
- Thresholds are heuristics — you may need to tune for your footage.
- For production: add async processing, progress UI, better quality controls, proper security, and tests.

Enjoy — feel free to fork and improve!

