import base64

from declutter.ui.sprites import HERO_SPRITES, sprite_data_uri, render_hero_sprites


def test_hero_sprites_has_nine_entries_with_required_keys():
    assert len(HERO_SPRITES) == 9
    required = {"filename", "top_pct", "left_pct", "size_px", "animation", "duration_s", "opacity"}
    for sprite in HERO_SPRITES:
        assert required.issubset(sprite.keys())


def test_sprite_data_uri_returns_valid_base64_png():
    uri = sprite_data_uri("sprite-ufo.png")
    assert uri.startswith("data:image/png;base64,")
    encoded = uri.removeprefix("data:image/png;base64,")
    decoded = base64.b64decode(encoded)
    assert decoded[:8] == b"\x89PNG\r\n\x1a\n"  # PNG magic bytes


def test_render_hero_sprites_includes_all_nine_images():
    html = render_hero_sprites()
    for sprite in HERO_SPRITES:
        assert f'data-sprite="{sprite["filename"]}"' in html
    assert html.count('class="sprite"') == 9
