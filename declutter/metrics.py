from collections import Counter

MAX_BUCKET_PCT_THRESHOLD = 0.6
MIN_FOLDERS = 2
MAX_FOLDERS = 15
MAX_DEPTH_THRESHOLD = 2


def _dest_name(item: dict) -> str:
    # categorizer output only carries src_path/dest_folder; tests may supply
    # src_name explicitly. Derive it from src_path when absent so both work.
    return item.get("src_name") or item["src_path"].rsplit("/", 1)[-1]


def compute_metrics(manifest: list[dict], plan: list[dict]) -> dict:
    total = len(manifest)
    if total == 0 or not plan:
        return {
            "max_bucket_pct": 0.0,
            "folder_count": 0,
            "max_depth": 0,
            "collision_count": 0,
            "score": 0.0,
            "passes_threshold": False,
        }

    folder_counts = Counter(item["dest_folder"] for item in plan)
    folder_count = len(folder_counts)
    max_bucket_pct = max(folder_counts.values()) / total
    max_depth = max(item["dest_folder"].count("/") + 1 for item in plan)

    dest_pairs = [(item["dest_folder"], _dest_name(item)) for item in plan]
    collision_count = len(dest_pairs) - len(set(dest_pairs))

    score = 1.0
    if max_bucket_pct > MAX_BUCKET_PCT_THRESHOLD:
        score -= (max_bucket_pct - MAX_BUCKET_PCT_THRESHOLD)
    if folder_count < MIN_FOLDERS:
        score -= 0.3
    if folder_count > MAX_FOLDERS:
        score -= 0.2
    if max_depth > MAX_DEPTH_THRESHOLD:
        score -= 0.2 * (max_depth - MAX_DEPTH_THRESHOLD)
    score -= 0.1 * collision_count
    score = max(0.0, min(1.0, score))

    passes_threshold = (
        max_bucket_pct <= MAX_BUCKET_PCT_THRESHOLD
        and MIN_FOLDERS <= folder_count <= MAX_FOLDERS
        and max_depth <= MAX_DEPTH_THRESHOLD
        and collision_count == 0
    )

    return {
        "max_bucket_pct": max_bucket_pct,
        "folder_count": folder_count,
        "max_depth": max_depth,
        "collision_count": collision_count,
        "score": score,
        "passes_threshold": passes_threshold,
    }
