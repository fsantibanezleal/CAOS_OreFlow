#!/usr/bin/env python3
"""Render the report's field inventory from the canonical boundary schemas."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "manuscripts/technical-report/contracts.tex"


def tex(value):
    return str(value).replace("\\", r"\textbackslash{}").replace("_", r"\_").replace("%", r"\%").replace("#", r"\#").replace("&", r"\&").replace("$", r"\$")


def description(schema):
    """Summarize constraints without treating serialization types as units."""
    if isinstance(schema, bool):
        return "any value" if schema else "no value permitted"
    if "$ref" in schema:
        return "reference " + schema["$ref"].split("/")[-1]
    kind = schema.get("type", "unspecified")
    if isinstance(kind, list):
        kind = " or ".join(kind)
    parts = [kind]
    if "const" in schema:
        parts.append("constant " + str(schema["const"]))
    if "enum" in schema:
        parts.append(f"{len(schema['enum'])} permitted values")
    for key in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "minItems", "maxItems", "minProperties"):
        if key in schema and abs(schema[key]) < 1e20:
            parts.append(f"{key} {schema[key]}")
    if "items" in schema:
        parts.append("items: " + description(schema["items"]))
    return "; ".join(parts)


def render():
    lines = [r"\begin{longtable}{>{\raggedright\arraybackslash}p{.47\linewidth}>{\raggedright\arraybackslash}p{.45\linewidth}}",
             r"\caption{Canonical OreFlow schema fields and declared constraints by record type. R denotes a required field; O denotes an optional field.}\label{tab:schema-fields}\\",
             r"\toprule Field & Schema type and constraints\\\midrule\endfirsthead",
             r"\toprule Field & Schema type and constraints\\\midrule\endhead"]
    for path in sorted((ROOT / "docs/contracts/schemas").glob("*.schema.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        lines.append(r"\midrule\multicolumn{2}{l}{\textbf{" + tex(path.stem.removesuffix(".schema")) + r"}}\\")
        for name, definition in [("root", schema), *schema.get("$defs", {}).items()]:
            properties = definition.get("properties", {})
            required = set(definition.get("required", []))
            if name != "root" and not properties:
                lines.append(tex(name) + " & " + tex(description(definition)) + r"\\")
            for field, spec in properties.items():
                label = field if name == "root" else name + "." + field
                lines.append(tex(label) + " (" + ("R" if field in required else "O") + ") & " +
                             tex(description(spec)) + r"\\")
    return "\n".join([*lines, r"\bottomrule\end{longtable}", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
            raise SystemExit("Report contract appendix differs from the canonical schemas")
    else:
        OUTPUT.write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
