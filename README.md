# Compatifont

Compatifont is a format and a list that say which open fonts can replace which proprietary fonts,
and how closely. A program that lacks Calibri can read here that Carlito has the same widths, and
draw the document with Carlito so that its lines break in the same places.

Status: draft. The format may still change, and there is no reader or checker yet.

## What it says

Each file in [`fonts/`](fonts) describes one open font family: its version, license, download
address and files, and each proprietary family that it can replace, at one of three levels:

| Level | Meaning |
|---|---|
| `layout` | the same lines, pages and glyph positions |
| `widths` | the same line breaks; line heights and kerning can differ |
| `look` | looks alike; lines break in other places |

Each claim also says why it is made: the font's maker says so, a known list says so, or a check
measured it.

```toml
[[compatible_with]]
family = "Calibri"
match = "widths"
basis = "maker"
reference = "https://github.com/googlefonts/carlito"
```

The full format is in [docs/SPEC.md](docs/SPEC.md).

## The fonts so far

| Open font | Replaces | Level |
|---|---|---|
| Liberation Sans | Arial | widths |
| Liberation Serif | Times New Roman | widths |
| Liberation Mono | Courier New | widths |
| Carlito | Calibri | widths |
| Caladea | Cambria | widths |
| Selawik | Segoe UI | look |

## License

[MIT](LICENSE)
