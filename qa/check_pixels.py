import json
import pathlib
from PIL import Image

ORDERS = {"baseline": ("red", "green"), "tapped": ("green", "red")}


def inspect_frame(path, name):
    order = ORDERS[name]
    with Image.open(path) as raw:
        img = raw.convert("RGB")
        points = [img.getpixel((img.width * i // 4, img.height // 2)) for i in (1, 3)]
    def color(rgb):
        r, g, b = rgb
        return "red" if r > 200 and g < 45 and b < 45 else "green" if g > 200 and r < 45 and b < 45 else "other"
    return {"rgb": points, "expected": order, "observed": list(map(color, points))}


def main():
    directory = pathlib.Path("evidence")
    results = {}
    for name in ORDERS:
        results[name] = inspect_frame(directory / f"{name}.png", name)
        with (directory / "pixel-check.json").open("w") as fp:
            json.dump(results, fp, indent=2)
        if tuple(results[name]["observed"]) != ORDERS[name]:
            raise SystemExit(f"Unexpected shader framebuffer: {name}, {results[name]['rgb']}")


if __name__ == "__main__":
    main()
