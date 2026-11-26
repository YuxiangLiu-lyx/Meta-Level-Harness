"""Protocol v2 data preparation helpers (validation80 and preregistered test-ID samples).

The grouping and selection code reproduces scripts/prepare_data.py exactly (same
union-find over family and normalized signature, same sort, same seed and RNG calls).
Held-out scenarios are handled by ID only; their content is never extracted or read.
"""
from collections import defaultdict
from fractions import Fraction
import random
import re
from pathlib import Path

from .backend import digest

GROUPING_SEED = 20261110
TEST_SAMPLE_SEED = 20261126


def grouped_order(rows, seed=GROUPING_SEED):
    """Return (shuffled groups, rng after shuffle, held-out IDs, eligible pool)."""
    heldout = {r["id"] for r in rows if r["split"] == "heldout"}
    heldout_signatures = {r["sig"] for r in rows if r["id"] in heldout}
    pool = [r for r in rows if r["id"] not in heldout and r["sig"] not in heldout_signatures]
    parents = {r["id"]: r["id"] for r in pool}

    def find(x):
        while parents[x] != x:
            parents[x] = parents[parents[x]]
            x = parents[x]
        return x

    seen = {}
    for row in pool:
        for key in [("family", row["family"]), ("signature", row["sig"])]:
            if key in seen:
                parents[find(row["id"])] = find(seen[key])
            seen[key] = row["id"]
    groups = defaultdict(list)
    for r in pool:
        groups[find(r["id"])].append(r)
    ordered = sorted((sorted(v, key=lambda r: r["id"]) for v in groups.values()), key=lambda g: g[0]["id"])
    rng = random.Random(seed)
    rng.shuffle(ordered)
    return ordered, rng, heldout, pool


def select_extended(rows, total, seed=GROUPING_SEED):
    """One scenario per shuffled group for the first `total` groups.

    The first 40 choices are exactly the original design20 + validation20 draws; later
    choices continue the same RNG stream (the original procedure extended)."""
    ordered, rng, heldout, pool = grouped_order(rows, seed)
    if total > len(ordered):
        raise ValueError(f"Only {len(ordered)} groups are available")
    selected = [rng.choice(group) for group in ordered[:total]]
    return selected, ordered, heldout, pool


def public_record(folder, scenario_id):
    """Same answer-free input construction as scripts/prepare_data.py."""
    folder = Path(folder)
    intent = (folder / "intent.md").read_text()
    match = re.search(r"##\s*Natural-Language Scenario\s*\n(.*)", intent, re.S)
    requirements = match.group(1).strip() if match else re.sub(r"^\s*(#[^\n]*\n)+", "", intent).strip()
    schema = (folder / "schema.cedarschema").read_text()
    return {"id": scenario_id, "requirements": requirements, "schema": schema}


def material_hashes(folder):
    folder = Path(folder)
    return {p.relative_to(folder).as_posix(): digest(p.read_bytes()) for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.relative_to(folder).parts}


def domain_of(scenario_id):
    return scenario_id.split("-", 1)[0]


def tier_of(scenario_id):
    match = re.search(r"-T(\d+)-\d+$", scenario_id)
    return int(match.group(1)) if match else None


def stratified_sample(ids, total, seed=TEST_SAMPLE_SEED):
    """Proportional stratified sample by domain (ID prefix), deterministic.

    Quotas: floor(total * n_d / N); the remaining units go to the largest fractional
    remainders, ties broken by a seeded shuffle of domain names. Within each domain, in
    sorted domain order, `rng.sample` draws from the sorted IDs. Returns sorted IDs."""
    ids = sorted(set(ids))
    if not 0 < total <= len(ids):
        raise ValueError("Sample size must be within the population")
    strata = defaultdict(list)
    for i in ids:
        strata[domain_of(i)].append(i)
    domains = sorted(strata)
    rng = random.Random(seed)
    tie_order = domains[:]
    rng.shuffle(tie_order)
    rank = {d: k for k, d in enumerate(tie_order)}
    exact = {d: Fraction(total * len(strata[d]), len(ids)) for d in domains}  # exact arithmetic
    quota = {d: int(exact[d]) for d in domains}
    remaining = total - sum(quota.values())
    for d in sorted(domains, key=lambda d: (-(exact[d] - quota[d]), rank[d]))[:remaining]:
        quota[d] += 1
    sample = []
    for d in domains:
        sample += rng.sample(strata[d], quota[d])
    assert len(sample) == total
    return sorted(sample), quota
