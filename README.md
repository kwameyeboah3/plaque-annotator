# Plaque Annotator v7

Plaque Annotator is a research tool for manually drawing and reviewing bounding boxes around cored and noncored amyloid plaques on image tiles.

[Open the web app](https://kwameyeboah3.github.io/plaque-annotator/) · [Windows ZIP](https://kwameyeboah3.github.io/plaque-annotator/downloads/Plaque_Annotator_v7_Windows.zip) · [Windows desktop executable](https://kwameyeboah3.github.io/plaque-annotator/downloads/Plaque_Annotator.exe) · [Releases](https://github.com/kwameyeboah3/plaque-annotator/releases)

## Use the tool

Use the public web workspace or extract the Windows ZIP and double-click **Plaque_Annotator_Offline.html** in a current browser. The browser and offline editions run the same annotation and export code. Visitors select their own PNG, JPEG or WebP tiles on their device. The included practice tile is synthetic and has no reference labels. Image files are read locally.

Reviewed tiles can be exported as YOLO, COCO or CSV. In YOLO, plaque types use class 0 for cored and class 1 for noncored. The detection-only copy uses class 0 for all plaques. Confirmed negatives keep an empty YOLO label. Drafts and flagged tiles are excluded from dataset exports. Project backups include all annotation statuses, without the image bytes. Reopen the same original image files using the same paths after restoring.

For the expert-review queue or an existing desktop project, open **Plaque_Annotator.exe** from the public Windows ZIP. It includes Python and Tk. Its default project folder is under `%LOCALAPPDATA%\Plaque Annotator\Projects`. The ZIP also includes the Python source and its launcher, which keep their existing default location beside the program. Desktop projects and browser backups use separate formats.

## Build and verify

Run these commands from the repository root with Python 3.10+ and Node 20+ available for the export check.

    python scripts/build.py
    python qa/desktop_smoke.py
    node qa/web_exports.cjs
    python qa/verify_exports.py

The generated docs folder contains the browser app, portable offline ZIP and source ZIP. Browser annotations are stored per site address. To move existing browser work, export a project backup on the previous site and use Quick guide → Restore project backup on the new site, then reopen the same images.

## Windows executable

The GitHub workflow builds Plaque_Annotator.exe on 64-bit Windows, tests saving, reopening and exporting, and adds the tested executable to the Windows ZIP. Commits to main publish the tested site and downloads to GitHub Pages. A manual run or a version tag beginning with v also builds the release files.

A researcher can also run the original source on Windows by opening START_PLAQUE_ANNOTATOR_V7.bat from the extracted package.
