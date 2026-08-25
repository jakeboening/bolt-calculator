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
css = (root / "css" / "style.css").read_text(encoding="utf-8")
js = "\n\n".join(path.read_text(encoding="utf-8") for path in source_files)
body = body_file.read_text(encoding="utf-8")

html = f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Bolt Stress Calculator</title>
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
