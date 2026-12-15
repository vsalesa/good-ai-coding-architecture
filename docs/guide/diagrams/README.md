# Diagram sources and rendering

The checked-in PNG and SVG diagrams are actually rendered with Graphviz from the corresponding editable DOT sources. Equivalent editable PlantUML (.puml) diagrams are also supplied; they depict the same workflow but have independent layouts. PlantUML was not installed in the authoring environment, so their render was not verified. To regenerate locally with reviewed versions:

```bash
for f in *.dot; do
  dot -Tsvg "$f" > "${f%.dot}.svg"
  dot -Gdpi=125 -Tpng "$f" > "${f%.dot}.png"
done

# Optional PlantUML output in a separate directory; requires PlantUML/Java
plantuml -tpng -o puml-png *.puml
plantuml -tsvg -o puml-svg *.puml
```

All diagrams are original conceptual diagrams, not empirical architecture discovery or screenshots from a real project. For actual project diagrams use measured dependency evidence, typed graph/trace data and deterministic rendering; mark every proposed state as proposed.
