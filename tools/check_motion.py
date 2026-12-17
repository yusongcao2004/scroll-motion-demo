"""Check reduced-motion coverage for the two small stylesheets in this demo."""

import argparse
from decimal import Decimal
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
NAME = r"[a-z][a-z0-9-]*"
STATIC_PROPERTIES = {"transform", "opacity"}
NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
ANIMATION_OPTIONS = (
    r"linear|ease(?:-in-out|-in|-out)?|step-start|step-end",
    r"none|forwards|backwards|both",
    r"normal|reverse|alternate|alternate-reverse",
    r"running|paused",
    rf"infinite|{NUMBER}",
)


def read_css(path):
    source = path.read_text(encoding="utf-8-sig")
    source = re.sub(r"/\*.*?\*/", " ", source, flags=re.DOTALL)
    if "/*" in source or any(char in source for char in "\"'\\"):
        raise ValueError(f"{path.name}: unsupported string, escape or unclosed comment")
    return source


def blocks(source):
    """Yield immediate children, leaving nested blocks intact for the caller."""
    start = depth = 0
    for pos, char in enumerate(source):
        if char == "{":
            if depth == 0:
                heading = source[start:pos].strip()
                body_start = pos + 1
            depth += 1
        elif char == "}":
            if depth == 0:
                raise ValueError("unexpected closing brace")
            depth -= 1
            if depth == 0:
                yield heading, source[body_start:pos]
                start = pos + 1
    if depth or source[start:].strip():
        raise ValueError("unfinished block or unsupported text outside a rule")


def declarations(body, allowed):
    values = {}
    for entry in body.split(";"):
        if not entry.strip():
            continue
        name, _, value = entry.partition(":")
        name, value = name.strip(), value.strip()
        if name not in allowed or name in values or not value or re.search(r"[{}!]", value):
            raise ValueError(f"unsupported or repeated declaration: {entry.strip()}")
        values[name] = value
    return values


def add_rule(rules, selector, body, allowed):
    if not re.fullmatch(r"\." + NAME, selector) or selector in rules:
        raise ValueError(f"expected a unique class selector, found {selector}")
    rules[selector] = declarations(body, allowed)


def parse_animation(value, keyframes):
    """Read one animation name and its duration from a simple shorthand."""
    name = None
    seen = set()
    times = []
    for token in value.split():
        time = re.fullmatch(rf"([+-]?{NUMBER})(?:ms|s)", token)
        if time or token == "auto":
            if len(times) == 2 or (token == "auto" and times) or (
                not times and time and Decimal(time[1]) < 0
            ):
                return None
            times.append(token)
            continue
        option = next((p for p in ANIMATION_OPTIONS if re.fullmatch(p, token)), None)
        if option is not None and option not in seen:
            seen.add(option)
        elif token in keyframes and token != "none" and name is None:
            name = token
        else:
            return None
    return (name, times[0] if times else "auto") if name else None


def scroll_timeline(value):
    match = re.fullmatch(r"(scroll|view)\(([^()]*)\)", value)
    if not match:
        return False
    params = match[2].strip()
    if not params:
        return True
    axis = r"(?:block|inline|x|y)"
    inset = rf"(?:auto|0|[+-]?{NUMBER}(?:px|em|rem|vw|vh|%))"
    other = r"(?:nearest|root|self)" if match[1] == "scroll" else rf"{inset}(?:\s+{inset})?"
    return bool(re.fullmatch(rf"{axis}(?:\s+{other})?|{other}(?:\s+{axis})?", params))


def motion_rules(source):
    keyframes, rules = {}, {}
    allowed = {"animation", "animation-timeline", "animation-range", "animation-duration"}
    for heading, body in blocks(source):
        if re.fullmatch(r"@supports\s*\(\s*animation-timeline\s*:\s*view\(\)\s*\)", heading):
            for selector, rule in blocks(body):
                add_rule(rules, selector, rule, allowed)
            continue
        match = re.fullmatch(r"@keyframes\s+(" + NAME + r")", heading)
        if not match:
            add_rule(rules, heading, body, allowed)
            continue
        name = match.group(1)
        if name in keyframes:
            raise ValueError(f"repeated @keyframes {name}")
        properties = set()
        for stops, frame in blocks(body):
            for stop in stops.split(","):
                stop = stop.strip()
                if stop not in {"from", "to"} and not (
                    re.fullmatch(NUMBER + "%", stop) and Decimal(stop[:-1]) <= 100
                ):
                    raise ValueError(f"unsupported keyframe selector: {stop}")
            properties.update(declarations(frame, STATIC_PROPERTIES))
        if not properties:
            raise ValueError(f"empty @keyframes {name}")
        keyframes[name] = properties

    required = {}
    for selector, values in rules.items():
        animation = parse_animation(values.get("animation", ""), keyframes)
        if animation is None:
            raise ValueError(f"{selector} must reference a single defined keyframe animation")
        name, duration = animation
        order = list(values)
        shorthand = order.index("animation")
        if "animation-duration" in values and order.index("animation-duration") > shorthand:
            duration = values["animation-duration"]
        if duration != "auto":
            raise ValueError(f"{selector} needs an automatic scroll animation duration")
        if not scroll_timeline(values.get("animation-timeline", "")):
            raise ValueError(f"{selector} needs a scroll or view timeline")
        if order.index("animation-timeline") < shorthand:
            raise ValueError(f"{selector} must set its timeline after the animation shorthand")
        required[selector] = keyframes[name]
    if not required:
        raise ValueError("no animated rules to check")
    return required


def check(motion, reduced):
    required = motion_rules(read_css(motion))
    overrides = {}
    for media, body in blocks(read_css(reduced)):
        if not re.fullmatch(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)", media):
            raise ValueError(f"expected a reduced-motion media query, found {media}")
        for selector, rule in blocks(body):
            add_rule(overrides, selector, rule, STATIC_PROPERTIES | {"animation"})
    for selector, properties in required.items():
        if selector not in overrides:
            raise ValueError(f"{selector} has no reduced-motion rule")
        values = overrides[selector]
        if values.get("animation") != "none":
            raise ValueError(f"{selector} needs animation: none under reduced motion")
        for prop in sorted(properties):
            if prop not in values:
                raise ValueError(f"{selector} is missing a static {prop} under reduced motion")
        if "transform" in values and values["transform"] != "none":
            raise ValueError(f"{selector} needs transform: none for the static layout")
        if "opacity" in values and not re.fullmatch(r"1(?:\.0+)?", values["opacity"]):
            raise ValueError(f"{selector} needs opacity: 1 for the fully visible static layout")
    return len(required)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stylesheets", nargs="*", type=Path, metavar="CSS")
    args = parser.parse_args()
    paths = args.stylesheets or [ROOT / "motion.css", ROOT / "reduced-motion.css"]
    if len(paths) != 2:
        parser.error("supply both motion and reduced-motion stylesheets, or neither")
    try:
        count = check(*paths)
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"PASS: reduced-motion coverage for {count} animated rules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
