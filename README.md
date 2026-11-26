# Compatifont

Compatifont is a format for a font to declare that it can replace another font, and how closely,
with a list of such declarations. Its main use is replacing proprietary fonts with open ones: a
program that lacks Calibri can read here that Carlito has the same widths, and draw the document
with Carlito so that its lines break in the same places.

Status: draft. The format may still change, and there is no reader or checker yet.

## What a description says

Each file in [`fonts/`](fonts) describes one font family: its version and files, and each family
that it can replace, at one of three levels:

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

A font can ship the same declaration beside its own files as `compatifont.toml`. The full format
is in [docs/SPEC.md](docs/SPEC.md).

## The list so far

| Font | Replaces | Level |
|---|---|---|
| Liberation Sans | Arial | widths |
| Liberation Serif | Times New Roman | widths |
| Liberation Mono | Courier New | widths |
| Carlito | Calibri | widths |
| Caladea | Cambria | widths |
| Selawik | Segoe UI | look |

## License

[MIT](LICENSE)
