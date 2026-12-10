# Fonts

`build.py` embeds these files in `index.html` so the page stays a single offline file.
They are the typefaces marimo uses, so the calculator matches a marimo notebook:
PT Sans for text, Lora for headings and Fira Mono for numbers and formulas.

| File | Family | License |
|---|---|---|
| `PTSans-Regular.woff2`, `PTSans-Bold.woff2` | PT Sans, ParaType | SIL OFL 1.1, [`OFL-ptsans.txt`](OFL-ptsans.txt) |
| `Lora-VariableFont_wght.woff2` | Lora (variable weight), The Lora Project Authors | SIL OFL 1.1, [`OFL-lora.txt`](OFL-lora.txt) |
| `FiraMono-Regular.woff2` | Fira Mono, Mozilla and Telefonica | SIL OFL 1.1, [`OFL-firamono.txt`](OFL-firamono.txt) |

The WOFF2 files are unmodified copies of the ones marimo 0.26.1 ships in
`marimo/_static/assets`. Keep them unmodified: PT Sans and Lora have Reserved Font Names,
and a subset or otherwise changed font may not be published under those names. The license
texts come from [google/fonts](https://github.com/google/fonts) (`ofl/ptsans`, `ofl/lora`,
`ofl/firamono`).

PT Sans and Lora have no Greek for β, ε, ν, σ and τ; the browser draws those with a system
font, as marimo does. Fira Mono covers Greek, so symbols and formulas render in one font.
