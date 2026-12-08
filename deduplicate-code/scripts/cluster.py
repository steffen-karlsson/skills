#!/usr/bin/env python3
"""Group jscpd's clone pairs into families and rank them.

jscpd reports pairs; a family of look-alikes shows up only as the pairs that link it.
This joins linked pairs (A~B, B~C) into one cluster and ranks clusters that span
different areas of the repo first: the likeliest missed existing implementations.

  cluster.py REPORT.json [--new-only] [--top N] [--area-depth N] [--json]

--new-only keeps clusters that gained a clone absent from the baseline (branch mode).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from typing import Any

Pair = dict[str, Any]  # one entry of the report's "duplicates"
Edge = tuple[int, int, Pair]  # node indices of both fragments, and the pair


@dataclass
class Fragment:
    file: str
    start: int
    end: int

    def overlaps(self, other: Fragment) -> bool:
        """Same file and overlapping by at least half of the shorter fragment."""
        if self.file != other.file:
            return False
        overlap = min(self.end, other.end) - max(self.start, other.start) + 1
        shorter = min(self.end - self.start, other.end - other.start) + 1
        return 2 * overlap >= shorter

    def absorb(self, other: Fragment) -> None:
        self.start, self.end = min(self.start, other.start), max(self.end, other.end)

    def __str__(self) -> str:
        return f"{self.file}:{self.start}-{self.end}"


@dataclass
class Cluster:
    members: list[str]
    areas: list[str]
    kinds: list[str]
    max_similarity: float
    new: bool


@dataclass
class FragmentGraph:
    """Fragments as nodes, clone pairs as edges, with union-find over the nodes."""

    fragments: list[Fragment] = field(default_factory=list)
    parent: list[int] = field(default_factory=list)

    def add(self, fragment: Fragment) -> int:
        """Index of the node for this fragment, merging it into an overlapping one."""
        for i, existing in enumerate(self.fragments):
            if existing.overlaps(fragment):
                existing.absorb(fragment)
                return i
        self.fragments.append(fragment)
        self.parent.append(len(self.parent))
        return len(self.fragments) - 1

    def root(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, i: int, j: int) -> None:
        self.parent[self.root(i)] = self.root(j)


def load_pairs(report_path: str) -> list[Pair]:
    with open(report_path) as fh:
        return json.load(fh).get("duplicates", [])


def fragment(side: dict[str, Any]) -> Fragment:
    return Fragment(side["name"], side["start"], side["end"])


def area(path: str, depth: int) -> str:
    """The first `depth` folders of a path, never including the file name."""
    folders = path.split("/")[:-1]
    return "/".join(folders[:depth]) or "."


def group_pairs(pairs: list[Pair]) -> tuple[FragmentGraph, dict[int, list[Edge]]]:
    """Join linked pairs: returns the graph and each cluster's edges keyed by root node."""
    graph = FragmentGraph()
    edges = [(graph.add(fragment(p["firstFile"])), graph.add(fragment(p["secondFile"])), p) for p in pairs]
    for i, j, _ in edges:
        graph.union(i, j)
    groups: dict[int, list[Edge]] = {}
    for i, j, pair in edges:
        if i != j:
            groups.setdefault(graph.root(i), []).append((i, j, pair))
    return graph, groups


def make_cluster(graph: FragmentGraph, edges: list[Edge], depth: int) -> Cluster:
    nodes = sorted({n for i, j, _ in edges for n in (i, j)}, key=lambda n: str(graph.fragments[n]))
    members = [graph.fragments[n] for n in nodes]
    pairs = [pair for _, _, pair in edges]
    return Cluster(
        members=[str(m) for m in members],
        areas=sorted({area(m.file, depth) for m in members}),
        kinds=sorted({p.get("method") or p.get("kind", "exact") for p in pairs}),
        max_similarity=max(p.get("similarity") or 1.0 for p in pairs),
        new=any(p.get("isNew") for p in pairs),
    )


def rank(clusters: list[Cluster]) -> list[Cluster]:
    """Most areas first, then most members, then highest similarity."""
    return sorted(clusters, key=lambda c: (-len(c.areas), -len(c.members), -c.max_similarity))


def build_clusters(pairs: list[Pair], depth: int, new_only: bool) -> list[Cluster]:
    graph, groups = group_pairs(pairs)
    clusters = [make_cluster(graph, edges, depth) for edges in groups.values()]
    if new_only:
        clusters = [c for c in clusters if c.new]  # older members stay as context
    return rank(clusters)


def format_text(clusters: list[Cluster], top: int) -> str:
    if not clusters:
        return "No similar code found."
    cross = sum(len(c.areas) > 1 for c in clusters)
    lines = [f"{len(clusters)} cluster(s), {cross} spanning more than one area.", ""]
    for n, c in enumerate(clusters[:top], 1):
        flag = " [new]" if c.new else ""
        lines.append(
            f"#{n} {', '.join(c.kinds)} · max ~{c.max_similarity:.2f} · "
            f"{len(c.members)} fragments in {len(c.areas)} area(s){flag}"
        )
        lines += [f"   {m}" for m in c.members]
    if len(clusters) > top:
        lines += ["", f"…{len(clusters) - top} more (raise --top to see them)."]
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report", help="jscpd-report.json from a run with -r json")
    ap.add_argument("--new-only", action="store_true", help="keep clusters with a clone new on this branch")
    ap.add_argument("--top", type=int, default=15, help="clusters to print (default 15)")
    ap.add_argument("--area-depth", type=int, default=2, help="folders that name an area (default 2)")
    ap.add_argument("--json", action="store_true", help="print clusters as JSON")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        pairs = load_pairs(args.report)
    except (OSError, ValueError) as e:
        print(f"Cannot read {args.report}: {e}", file=sys.stderr)
        return 2
    clusters = build_clusters(pairs, args.area_depth, args.new_only)
    if args.json:
        print(json.dumps([asdict(c) for c in clusters], indent=1))
    else:
        print(format_text(clusters, args.top))
    return 0


if __name__ == "__main__":
    sys.exit(main())
