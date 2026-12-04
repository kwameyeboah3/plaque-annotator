"""Build a static site and portable Windows download with the same annotation UI."""
import base64
from pathlib import Path
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SITE = ROOT / "docs"
DOWNLOADS = SITE / "downloads"
BROWSER_FILES = ("styles.css", "model.js", "app.js")
PACKAGE_NAME = "Plaque_Annotator_v7_Windows.zip"
SOURCE_NAME = "Plaque_Annotator_v7_Source.zip"


def offline_page(page, script):
    page = page.replace('data-edition="web"', 'data-edition="offline"')
    page = page.replace("script-src 'self'", "script-src 'unsafe-inline'")
    page = page.replace('<link rel="stylesheet" href="styles.css">',
                        "<style>" + (WEB / "styles.css").read_text(encoding="utf-8") + "</style>")
    for name in ("practice.js", "model.js", "app.js"):
        code = script if name == "practice.js" else (WEB / name).read_text(encoding="utf-8")
        page = page.replace('<script src="' + name + '"></script>',
                            "<script>" + code.replace("</script", "<\\/script") + "</script>")
    page = page.replace('id="source-link"', 'hidden id="source-link"')
    return page.replace('href="downloads/' + PACKAGE_NAME + '" download', 'hidden')


def build():
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    (SITE / ".nojekyll").write_bytes(b"")
    page = (WEB / "index.html").read_text(encoding="utf-8")
    encoded = base64.b64encode((ROOT / "assets" / "practice-tile.jpg").read_bytes()).decode("ascii")
    script = "window.PRACTICE_JPEG = '" + encoded + "';\n"
    (SITE / "index.html").write_text(page, encoding="utf-8")
    (SITE / "practice.js").write_text(script, encoding="utf-8")
    for name in BROWSER_FILES:
        shutil.copyfile(WEB / name, SITE / name)
    with ZipFile(DOWNLOADS / PACKAGE_NAME, "w", ZIP_DEFLATED) as archive:
        archive.writestr("Plaque_Annotator_Offline.html", offline_page(page, script))
        for name in ("START_PLAQUE_ANNOTATOR_V7.bat", "Plaque_Annotator_v7_Dataset_V3.py",
                     "README_Plaque_Annotator_v7.txt"):
            archive.write(ROOT / "windows" / name, name)
        archive.write(ROOT / "windows" / "Start_here.txt", "Start_here.txt")
    # A source mirror can be built from this archive without the site's hosting identity.
    with ZipFile(DOWNLOADS / SOURCE_NAME, "w", ZIP_DEFLATED) as archive:
        for folder in ("web", "assets", "windows", "scripts", "qa", ".github"):
            for path in sorted((ROOT / folder).rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    archive.write(path, path.relative_to(ROOT))
        for name in ("README.md", ".gitignore"):
            archive.write(ROOT / name, name)
    print("Built the browser site, Windows ZIP and source ZIP.")


if __name__ == "__main__":
    build()
