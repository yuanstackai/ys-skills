#!/usr/bin/env python3
"""Inspect one local SVG for import side effects and structural output issues.

Reads the explicit input only, emits a JSON receipt, never renders or rewrites it.
This conservative checker is not a sanitizer or proof of visual equivalence.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
URL_PATTERN = re.compile(r"url\(\s*['\"]?([^)'\"]+)['\"]?\s*\)", re.IGNORECASE)


def inspect_svg(path: Path) -> dict:
    data = path.read_bytes()
    result = {
        "path": str(path), "sha256": hashlib.sha256(data).hexdigest(),
        "issues": [], "animation_present": False,
        "visual_verified": False, "browser_executed": False,
    }

    def issue(code: str, location: str):
        result["issues"].append({"code": code, "location": location})

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        issue("xml_encoding", "document")
        result["status"] = "fail"
        return result
    if re.search(r"<!DOCTYPE|<!ENTITY|<\?xml-stylesheet", text, re.IGNORECASE):
        issue("xml_directive", "document")
        result["status"] = "fail"
        return result
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        issue("xml_parse", "document")
        result["status"] = "fail"
        return result
    if root.tag != f"{{{SVG_NS}}}svg":
        issue("root_namespace", "root")
    try:
        values = [float(value) for value in re.split(r"[\s,]+", root.get("viewBox", "").strip())]
        if len(values) != 4 or not all(math.isfinite(value) for value in values) or values[2] <= 0 or values[3] <= 0:
            raise ValueError
        result["viewbox"] = values
    except ValueError:
        issue("viewbox", "root")

    ids = set()
    references = []
    for element in root.iter():
        tag = element.tag.rsplit("}", 1)[-1]
        location = tag + ("#" + element.get("id") if element.get("id") else "")
        if not element.tag.startswith(f"{{{SVG_NS}}}"):
            issue("foreign_namespace", location)
        if tag.lower() in {"script", "foreignobject"}:
            issue("active_element", location)
        if tag in {"animate", "animateTransform", "animateMotion", "set"}:
            result["animation_present"] = True
            animated_attribute = element.get("attributeName", "").rsplit(":", 1)[-1].lower()
            if animated_attribute.startswith("on"):
                issue("animated_event", location)
            if animated_attribute in {"href", "src"}:
                values = [element.get("from", ""), element.get("to", ""), *element.get("values", "").split(";")]
                if any(value and not value.strip().startswith("#") for value in values):
                    issue("animated_resource", location)
        element_id = element.get("id")
        if element_id:
            if element_id in ids:
                issue("duplicate_id", location)
            ids.add(element_id)
        for name, value in element.attrib.items():
            local = name.rsplit("}", 1)[-1]
            if local.lower().startswith("on"):
                issue("event_handler", location)
            if local in {"href", "src"}:
                if value.startswith("#"):
                    references.append((value[1:], location))
                else:
                    issue("external_resource", location)
            for match in URL_PATTERN.finditer(value):
                resource = match[1].strip()
                if resource.startswith("#"):
                    references.append((resource[1:], location))
                else:
                    issue("external_resource", location)
        if tag == "style":
            css = "".join(element.itertext())
            if re.search(r"@import|expression\(|javascript:", css, re.IGNORECASE):
                issue("external_css", location)
            if re.search(r"animation(?:-name)?\s*:", css, re.IGNORECASE):
                result["animation_present"] = True
            for match in URL_PATTERN.finditer(css):
                resource = match[1].strip()
                if resource.startswith("#"):
                    references.append((resource[1:], location))
                else:
                    issue("external_resource", location)
    for reference, location in references:
        if reference not in ids:
            issue("unresolved_reference", location)
    if root.get("aria-hidden") != "true":
        labelled = root.get("aria-labelledby", "").split()
        title = root.find(f"{{{SVG_NS}}}title")
        has_title = title is not None and bool("".join(title.itertext()).strip())
        if root.get("role") != "img" or not has_title or not labelled or any(ref not in ids for ref in labelled):
            issue("accessible_name", "root")
    result["status"] = "pass" if not result["issues"] else "fail"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = inspect_svg(args.input)
    except OSError as error:
        parser.exit(2, f"Cannot read requested SVG: {error.strerror}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
