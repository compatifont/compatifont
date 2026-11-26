# Compatifont

Compatifont is a format for a font to declare that it can replace another font, and in which
ways, with a list of such declarations. Its main use is replacing proprietary fonts with open ones:
a program that lacks Calibri can read here that Carlito has the same widths, and draw the document
with Carlito so that its lines break in the same places.

Status: draft. The format may still change, and there is no reader or checker yet.

## What a description says

Each file in [`fonts/`](fonts) describes one font family: its version and files, and each family
that it can replace. For each replaced family it lists which items give the same result, named as
OpenType names them:

```toml
[[compatible_with]]
family_name = "Calibri"
basis = "maker"
reference = "https://github.com/googlefonts/carlito"
subfamilies = { Regular = "Regular", Bold = "Bold", Italic = "Italic", "Bold Italic" = "Bold Italic" }

[compatible_with.items]
"hmtx.advanceWidth" = "equal"
```

An item can be `equal`, within a tolerance, `differs` or `absent`; an item that is not listed is
unchecked. Each declaration also says why it is made: the font's maker says so, a known list says
so, or a check measured it. Programs compute levels from the items: `widths` when the advance
widths are equal, `layout` when every value that text layout reads is equal.

A font can ship the same declaration beside its own files as `compatifont.toml`. The full format
is in [docs/SPEC.md](docs/SPEC.md).

## The list so far

| Font | Replaces | What is known |
|---|---|---|
| Liberation Sans | Arial | equal widths |
| Liberation Serif | Times New Roman | equal widths |
| Liberation Mono | Courier New | equal widths |
| Carlito | Calibri | equal widths |
| Caladea | Cambria | equal widths |
| Selawik | Segoe UI | kerning differs; nothing else checked |

## License

[MIT](LICENSE)
