# Gear artwork

The detailed amp and effect drawings in the app come from here. You only need this
folder to change the drawings; building the app itself does not use it.

```
boards.json     the source drawings, one per amp and effect type, as markup
upgrade.css     the lighting, surface and hardware layer over them
art_app.css     what the app needs on top (scaling, focus rings, test marks)
gen_art.py      writes src/art.json (templates) and src/art.css (scoped styles + fonts)
fonts.py        embeds the lettering, cut down to the glyphs the drawings use
labels.py       checks every printed control label against a real parameter
```

```
pip install fonttools brotli     # only for the font step
python3 tools/art/gen_art.py     # then: python3 build.py
python3 tools/art/labels.py      # lists any label with no matching parameter
```

The app finds each control in a drawing by the label printed under it, so a
drawing's labels must match the parameter names. Fonts are downloaded from Google
Fonts once, when you run the generator, and kept inline; the built page makes no
font requests.
