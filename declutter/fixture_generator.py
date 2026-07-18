import random
import shutil
from pathlib import Path

MESS_LEVEL_COUNTS = {
    "light": 15,
    "medium": 40,
    "heavy": 80,
}

CATEGORIES = {
    "screenshots": {
        "templates": ["Screenshot {date}", "Screen Shot {date} at {time}"],
        "ext": ".png",
    },
    "photos": {
        "templates": ["IMG_{n:04d}", "vacation_photo_{n}", "family_{n}"],
        "ext": ".jpg",
    },
    "documents": {
        "templates": ["project_notes_{n}", "meeting_notes_{date}", "draft_{n}_v2"],
        "ext": ".docx",
    },
    "downloads": {
        "templates": ["installer_{n}", "setup_{n}", "download_{n}"],
        "ext": ".dmg",
    },
    "invoices": {
        "templates": ["invoice_{month}", "receipt_{n}"],
        "ext": ".pdf",
    },
    "sensitive": {
        "templates": [
            "2024_Tax_Return_{n}", "medical_records_{month}",
            "passport_scan_{n}", "bank_statement_{month}",
        ],
        "ext": ".pdf",
    },
    "misc": {
        "templates": ["untitled_{n}", "new_file_{n}", "notes"],
        "ext": ".txt",
    },
}

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]


def generate_fixture(target_dir, mess_level: str, seed: int) -> None:
    if mess_level not in MESS_LEVEL_COUNTS:
        raise ValueError(
            f"unknown mess_level {mess_level!r}; expected one of {sorted(MESS_LEVEL_COUNTS)}"
        )

    target_dir = Path(target_dir)
    if target_dir.exists():
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True)

    count = MESS_LEVEL_COUNTS[mess_level]
    rng = random.Random(seed)

    categories = list(CATEGORIES.keys())
    for i in range(count):
        category = rng.choice(categories)
        spec = CATEGORIES[category]
        template = rng.choice(spec["templates"])
        ext = spec["ext"]
        name = template.format(
            n=rng.randint(1000, 9999),
            date=f"2024-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
            time=f"{rng.randint(0, 23):02d}.{rng.randint(0, 59):02d}.{rng.randint(0, 59):02d}",
            month=rng.choice(MONTHS),
        )
        path = target_dir / f"{name}{ext}"
        # avoid accidental collisions across categories on the same seed
        suffix = 1
        while path.exists():
            path = target_dir / f"{name}_{suffix}{ext}"
            suffix += 1
        content_size = rng.randint(100, 5000)
        path.write_bytes(rng.randbytes(content_size))
