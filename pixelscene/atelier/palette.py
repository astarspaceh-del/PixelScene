"""Resolve finish names without loading any external palettes."""

# Exact palette names are convenience defaults. An explicit finish always wins.
MATERIALS = {
    "oak": "plank",
    "walnut": "timber",
    "dark": "darkwood",
    "tile": "limestone",
    "inlay": "slate",
    "iron": "iron",
    "steel": "zinc",
    "brass": "gilt",
    "gold": "gilt",
    "leaf": "leaf",
    "jade": "leaf",
    "pine": "needles",
    "pot": "terracotta",
    "sky": "pane",
    "glass": "pane",
    "glaze": "pane",
    "lamp": "light",
    "glow": "light",
    "ember": "flame",
    "velvet": "velvet",
    "cushion": "upholstery",
    "cloth": "upholstery",
    "edge": "brass",
    "paper": "paper",
    "ivory": "marble",
    "shingle": "roof_dark",
}
PATTERNS = {
    "wood": "timber",
    "tile": "roof_dark",
    "brick": "brick",
    "glass": "pane",
    "plain": "plain",
    "plaster": "plaster",
    "water": "water",
}
FINISHES = set(
    """
plain snow_cobble snow_curb snow_road parquet_panel plaster water brick brickside masonry cedar clapboard board_side loading
frame green red darkwood pine post shutter board beam zinc iron mail edge brass
patina roof_dark copper pane mistpane linen bayglass cafe entry freight
stone lintel concrete keystone ledge coping trim cobble flagstone curb road
paving snow ice snowleaf leaf brush needles twig bark bark_frost
block tile limestone basalt slate cleave silt plank timber tie parquet
verdigris plate amber flag rope gilt flame aqua window light velvet upholstery
paper marble terracotta damask carpet enamel leather letter
""".split()
)


def role(name, m):
    key = m.get("finish", MATERIALS.get(name, PATTERNS.get(m["pattern"], m["pattern"])))
    if key not in FINISHES:
        raise ValueError(f"Unknown atelier finish {key} on {name}")
    return key
