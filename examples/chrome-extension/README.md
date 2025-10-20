Chrome Extension: Signed Download Link Rewriter

What it does
- Scans the current page for download links (e.g., .zip, .mp4, .pdf)
- Requests a backend to generate time-bound signed URLs
- Rewrites the links in-place to the signed ones

How to install (development)
- Open chrome://extensions
- Enable Developer mode
- Click Load unpacked and select this folder (examples/chrome-extension)
- Click the extension’s Options to set your API Base URL and optional API key

Backend requirements
- Expose GET /sign?url=<raw-url> returning JSON like {"signed": "..."}
- Enable CORS for the extension origin

Example backend provided under server/ using FastAPI.

Build a ZIP for GitHub releases
- python build_zip.py --out dist/chrome-extension.zip
- Upload the ZIP to a GitHub Release
- Users can download, unzip, then Load unpacked in chrome://extensions
