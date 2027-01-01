# Fonts

Subsets of open-licensed (SIL OFL 1.1) Google Fonts, trimmed with `pyftsubset` (`fonttools`) and embedded directly into each SVG card as base64 WOFF data URIs so custom typography renders inside GitHub `<img>` tags without external network requests.

| File | Family | Weight / Style | Role |
| --- | --- | --- | --- |
| `serif-400.woff` | Instrument Serif | 400 Regular | Display titles & hero name |
| `serif-italic.woff` | Instrument Serif | 400 Italic | Subtle editorial accents |
| `sans-400.woff` | Plus Jakarta Sans | 400 Regular | Body descriptions |
| `sans-600.woff` | Plus Jakarta Sans | 600 SemiBold | Card titles & metrics |
| `mono-400.woff` | JetBrains Mono | 400 Regular | Eyebrows, tags & axis labels |
| `mono-500.woff` | JetBrains Mono | 500 Medium | Badges & footer metadata |

## Re-subsetting command

```bash
python -m fontTools.subset SOURCE.ttf \
  --output-file=OUT.woff \
  --flavor=woff \
  --unicodes="U+0020-007E,U+00A0,U+00B0,U+00B7,U+00D7,U+2013,U+2014,U+2018,U+2019,U+201C,U+201D,U+2022,U+2026,U+2192,U+2197,U+2605" \
  --layout-features="kern,liga" \
  --no-hinting \
  --desubroutinize
```
