# Atlas app icons

The canonical source is `gaica.svg`. Regenerate the standalone web app
and Apple touch icons with Inkscape:

```sh
cd docs/architecture/icons
for size in 180 192 512; do
  inkscape gaica.svg --export-width="$size" --export-height="$size" \
    --export-filename="gaica-$size.png"
done
```

The 180px image is referenced by the Apple touch icon link. The 192px and
512px images are referenced by `../app.webmanifest`.
