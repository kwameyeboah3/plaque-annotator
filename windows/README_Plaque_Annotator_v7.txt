PLAQUE ANNOTATOR v7 — DATASET V3 EDITION
======================================

This is an update of the earlier Plaque Annotator v6 application. It requires
Python 3.10 or newer. The local desktop version uses only the standard library;
no pip installation is needed.

ON WINDOWS
1. Extract the whole ZIP to E:\plq-annot\ (or another empty folder).
2. Double-click START_PLAQUE_ANNOTATOR_V7.bat.
3. If the browser does not open, visit http://127.0.0.1:8765.
4. Click Choose folder and select the directory holding your images.
5. Keep the command window running while annotating.
6. Use Ctrl+C in the console to stop the server.

ALTERNATIVE: Open PowerShell in the ZIP's extracted folder and run:
    py -3 Plaque_Annotator_v7_Dataset_V3.py

TO OPEN A SPECIFIC DATASET FOLDER FROM THE TERMINAL:
    py -3 Plaque_Annotator_v7_Dataset_V3.py --images "E:\V3_images_to_annotate"

The app recognizes these source directories automatically:
    images_to_annotate/train/*.png
    images_to_annotate/validation/*.png
    images_to_annotate/test/*.png

It also recognizes your training screening groups:
    images_to_annotate/cored_priority/*.png
    images_to_annotate/other_plaque_review/*.png
    images_to_annotate/likely_negative_review/*.png
All three screening folders map to the training partition, not three classes.
If you open a flat validation folder or flat test folder, the directory's name
sets the corresponding split.

MANUAL ANNOTATION
- Draw bounding boxes yourself. No model boxes are added automatically.
- Box type Cored is class 0.
- Box type Noncored is class 1 (exported as non_cored in the YOLO YAML).
- On mixed images annotate EVERY visible plaque of both types.
- For confirmed plaque-free tiles, click 'No plaques (empty)'.
- If unsure of an image, use 'Flag for my review' rather than assigning false
  negative labels.
- 'Save & mark reviewed' finalizes an image for export.

DATA AND EXPORTS
- Saved annotation JSONs live in 'Plaque_Annotations_v7/sources/<source_id>/annotations'.
- Export data from the browser using the YOLO (detection AND plaque types) option.
- Both detection and plaque_types datasets include verified zero-box images.
- Export folders are versioned/timestamped, and original input images stay unchanged.
- Original filenames are preserved unless an actual filename/stem conflict requires
  an appended unique suffix. Source identities are also recorded in export_manifest.csv.
- 'validation' becomes 'val' in Ultralytics YOLO exports.
- Your v6 annotations are NOT overwritten or automatically imported by v7.
- Do not annotate by modifying the source image pixels. Review exported labels before training.

OPTIONAL EXPERT VERIFICATION
- v7 retains the existing selected-image expert review workflow.
- Local Windows owner mode runs only on 127.0.0.1 without passwords.
- For separate owner/reviewer accounts, configure distinct 12+-character
  PLAQUE_OWNER_PASSWORD and PLAQUE_REVIEWER_PASSWORD environment variables.
- DO NOT publish directly to the public Internet. Use a properly authenticated
  TLS/HTTPS reverse proxy for remote expert access.

TROUBLESHOOTING
- If port 8765 is busy, run: py -3 Plaque_Annotator_v7_Dataset_V3.py --port 8766
  and open http://127.0.0.1:8766.
- If you choose the application folder as image source, the app may reject it
  because its annotation-output folder would be nested within images. Select
  the actual folder containing the PNG/JPG tiles instead.
- Keep backup copies of the annotation JSONs and exported YOLO labels.
