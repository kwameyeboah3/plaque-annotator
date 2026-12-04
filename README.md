# Plaque Annotator v7

Plaque Annotator is a research tool for manually drawing and reviewing bounding boxes around cored and noncored amyloid plaques on image tiles.

[Open the web app](https://kwameyeboah3.github.io/plaque-annotator/) · [Download for Windows](https://kwameyeboah3.github.io/plaque-annotator/downloads/Plaque_Annotator_v7_Windows.zip) · [Releases](https://github.com/kwameyeboah3/plaque-annotator/releases)

## Use the tool

Use the public web workspace or extract the Windows ZIP and double-click **Plaque_Annotator_Offline.html** in a current browser. The browser and offline editions run the same annotation and export code. Visitors select their own PNG, JPEG or WebP tiles on their device. The included practice tile is synthetic and has no reference labels. Image files are read locally.

Reviewed tiles can be exported as YOLO, COCO or CSV. In YOLO, plaque types use class 0 for cored and class 1 for noncored. The detection-only copy uses class 0 for all plaques. Confirmed negatives keep an empty YOLO label. Drafts and flagged tiles are excluded from dataset exports. Project backups include all annotation statuses, without the image bytes. Reopen the same original image files using the same paths after restoring.

The original Python v7 desktop application and its Windows launcher are included in the Windows ZIP. Use that edition for the expert-review queue or an existing desktop project. It uses Python 3.10 or newer with Tk. Its annotation file format is independent of the browser project backup. When packaging a native executable, the frozen application writes its default project data under LocalAppData/Plaque Annotator/Projects. The Python source launcher keeps its existing default location beside the program.

## Build and verify

Run these commands from the repository root with Python 3.10+ and Node 20+ available for the export check.

    python scripts/build.py
    python qa/desktop_smoke.py
    node qa/web_exports.cjs
    python qa/verify_exports.py

The generated docs folder is ready for GitHub Pages. It contains the browser app, the Windows portable ZIP and the source ZIP. After editing the app, rebuild and commit the updated docs folder. Browser annotations are stored per site address. To move existing browser work, export a project backup on the previous site and use Quick guide → Restore project backup on the new site, then reopen the same images.

## Windows executable

The manual GitHub Actions workflow builds Plaque_Annotator.exe on a Windows runner with Python and Tk, then exercises the packaged application before attaching it as a workflow artifact. A version tag beginning with v also creates or updates the matching GitHub Release and attaches the Windows executable, portable ZIP and source ZIP. Publishing requires write access to the destination repository.

A researcher can also run the original source on Windows by opening START_PLAQUE_ANNOTATOR_V7.bat from the extracted package.
