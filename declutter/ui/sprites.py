import base64
from pathlib import Path

_ASSETS_DIR = Path(__file__).parent / "assets"

HERO_SPRITES = [
    {"filename": "sprite-ufo.png", "top_pct": 6, "left_pct": 6, "size_px": 60,
     "animation": "driftA", "duration_s": 6, "opacity": 0.85},
    {"filename": "sprite-smallufo.png", "top_pct": 44, "left_pct": 44, "size_px": 58,
     "animation": "driftB", "duration_s": 5, "opacity": 0.8},
    {"filename": "sprite-redship.png", "top_pct": 10, "left_pct": 80, "size_px": 42,
     "animation": "driftB", "duration_s": 7, "opacity": 0.75},
    {"filename": "sprite-drone.png", "top_pct": 75, "left_pct": 72, "size_px": 30,
     "animation": "spin-slow", "duration_s": 12, "opacity": 0.6},
    {"filename": "sprite-boss.png", "top_pct": 2, "left_pct": 38, "size_px": 44,
     "animation": "driftC", "duration_s": 8, "opacity": 0.55},
    {"filename": "sprite-fighter1.png", "top_pct": 38, "left_pct": 2, "size_px": 34,
     "animation": "driftA", "duration_s": 5.5, "opacity": 0.65},
    {"filename": "sprite-gbship.png", "top_pct": 88, "left_pct": 52, "size_px": 30,
     "animation": "driftB", "duration_s": 6.5, "opacity": 0.6},
    {"filename": "sprite-falcon.png", "top_pct": 42, "left_pct": 90, "size_px": 36,
     "animation": "driftC", "duration_s": 7.5, "opacity": 0.7},
    {"filename": "sprite-seedship.png", "top_pct": 78, "left_pct": 22, "size_px": 38,
     "animation": "driftA", "duration_s": 9, "opacity": 0.55},
]


def sprite_data_uri(filename: str) -> str:
    data = (_ASSETS_DIR / filename).read_bytes()
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def render_hero_sprites() -> str:
    tags = []
    for sprite in HERO_SPRITES:
        anim = "linear" if sprite["animation"] == "spin-slow" else "ease-in-out alternate"
        tags.append(
            f'<img class="sprite" data-sprite="{sprite["filename"]}" '
            f'src="{sprite_data_uri(sprite["filename"])}" '
            f'style="top:{sprite["top_pct"]}%; left:{sprite["left_pct"]}%; '
            f'width:{sprite["size_px"]}px; height:{sprite["size_px"]}px; '
            f'opacity:{sprite["opacity"]}; '
            f'animation: {sprite["animation"]} {sprite["duration_s"]}s {anim} infinite;">'
        )
    return "".join(tags)
