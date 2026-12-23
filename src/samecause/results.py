"""Turn saved per-case results into the published numbers, so a table can never drift from the data."""
import numpy as np

START, END = "<!-- results:start -->", "<!-- results:end -->"


def hits(rows: list[int | None], k: int) -> np.ndarray:
    """rows: the place of the first true match, or None when it was not found."""
    return np.array([float(r is not None and r <= k) for r in rows])


def interval(a: np.ndarray, b: np.ndarray, group: list[int], rounds: int = 5000) -> tuple[float, float, float]:
    """a minus b with a 95% range. Whole causes are resampled, because reports of one incident are not independent."""
    group = np.array(group)
    names = np.unique(group)
    gain = np.array([(a - b)[group == g].sum() for g in names])
    size = np.array([(group == g).sum() for g in names])
    pick = np.random.default_rng(0).integers(0, len(names), (rounds, len(names)))
    low, high = np.percentile(gain[pick].sum(1) / size[pick].sum(1), [2.5, 97.5])
    return gain.sum() / size.sum(), low, high


def percent(values: np.ndarray) -> str:
    return f"{100 * values.mean():.0f}%"


def table(saved: dict) -> str:
    """The README table. A judge only reorders search's top 10, so its top 10 is search's top 10."""
    lines = ["| Method | Right match first | Right match in top 10 |", "|---|---|---|"]
    for row in saved["systems"]:
        first, ten = hits(row["place"], 1), hits(row["place"], 10)
        name = f"**{row['name']}**" if row.get("best") else row["name"]
        lines.append(f"| {name} | {percent(first)} | {percent(ten)} |")
    return "\n".join(lines)


def replace_block(text: str, block: str) -> str:
    before, _, rest = text.partition(START)
    _, found, after = rest.partition(END)
    if not found:
        raise ValueError("the results markers are missing")
    return f"{before}{START}\n{block}\n{END}{after}"


def regressions(saved: list[int | None], fresh: list[int | None], k: int = 10) -> tuple[list[int], list[int]]:
    """Cases lost and cases gained at top k, by position."""
    a, b = hits(saved, k), hits(fresh, k)
    return [i for i in range(len(a)) if a[i] > b[i]], [i for i in range(len(a)) if b[i] > a[i]]
