import base64
from pathlib import Path

root = Path(__file__).resolve().parent
source_files = [
    root / "js" / "data.js",
    root / "js" / "materials.js",
    root / "js" / "calculator.js",
    root / "js" / "cases.js",
    root / "js" / "format.js",
    root / "js" / "app.js",
]
body_file = root / "index.body.html"

# marimo's fonts, embedded so index.html stays a single offline file (see css/fonts/README.md).
FONTS = [
    ("PT Sans", "normal", "400", "PTSans-Regular.woff2"),
    ("PT Sans", "normal", "700", "PTSans-Bold.woff2"),
    ("Lora", "normal", "400 700", "Lora-VariableFont_wght.woff2"),
    ("Fira Mono", "normal", "400", "FiraMono-Regular.woff2"),
]
font_faces = "\n".join(
    "@font-face {"
    f' font-family: "{family}"; font-style: {style}; font-weight: {weight}; font-display: swap;'
    " src: url(data:font/woff2;base64,"
    + base64.b64encode((root / "css" / "fonts" / name).read_bytes()).decode("ascii")
    + ') format("woff2"); }'
    for family, style, weight, name in FONTS
)
css = font_faces + "\n\n" + (root / "css" / "style.css").read_text(encoding="utf-8")
theme_js = (root / "js" / "theme.js").read_text(encoding="utf-8")
js = "\n\n".join(path.read_text(encoding="utf-8") for path in source_files)
body = body_file.read_text(encoding="utf-8")

html = f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Bolt Stress Calculator</title>
    <script>
{theme_js}
    </script>
    <style>
{css}
    </style>
  </head>
  <body>
{body}
    <script>
{js}
    </script>
  </body>
</html>
"""

(root / "js" / "bolt-calculator.js").write_text(js, encoding="utf-8")
(root / "index.html").write_text(html, encoding="utf-8")
print("Built self-contained index.html")
