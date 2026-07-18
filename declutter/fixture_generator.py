import random
from pathlib import Path

MESS_LEVEL_COUNTS = {
    "light": 15,
    "medium": 40,
    "heavy": 80,
}

CATEGORY_TEMPLATES = {
    "screenshots": ["Screenshot {date}", "Screen Shot {date} at {time}"],
    "photos": ["IMG_{n:04d}", "vacation_photo_{n}", "family_{n}"],
    "documents": ["project_notes_{n}", "meeting_notes_{date}", "draft_{n}_v2"],
    "downloads": ["installer_{n}", "setup_{n}", "download_{n}"],
    "invoices": ["invoice_{month}", "receipt_{n}"],
    "sensitive": [
        "2024_Tax_Return_{n}", "medical_records_{month}",
        "passport_scan_{n}", "bank_statement_{month}",
    ],
    "misc": ["untitled_{n}", "new_file_{n}", "notes"],
}

EXTENSIONS = {
    "screenshots": ".png",
    "photos": ".jpg",
    "documents": ".docx",
    "downloads": ".dmg",
    "invoices": ".pdf",
    "sensitive": ".pdf",
    "misc": ".txt",
}

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]


def generate_fixture(target_dir, mess_level: str, seed: int) -> None:
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    count = MESS_LEVEL_COUNTS[mess_level]
    rng = random.Random(seed)

    categories = list(CATEGORY_TEMPLATES.keys())
    for i in range(count):
        category = rng.choice(categories)
        template = rng.choice(CATEGORY_TEMPLATES[category])
        ext = EXTENSIONS[category]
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
        path.write_bytes(bytes(rng.getrandbits(8) for _ in range(content_size)))
