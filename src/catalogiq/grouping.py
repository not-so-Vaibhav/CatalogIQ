"""Graph connected components and hierarchical clustering chain guard for group formation.

Forms candidate duplicate clusters from scored pairs above the low-confidence cutoff.
Applies Scipy average-linkage hierarchical clustering to break transitive drift
("chaining": A~B and B~C !=> A~C) whenever a component's minimum internal pairwise
score drops below chain_min_pair_score (0.55) or size exceeds max_group_size (20).

Selects suggested canonical / golden records based on non-null attribute completeness,
with deterministic tie-breaking by listing_id.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from catalogiq.config import RulesConfig, load_rules_config
from catalogiq.scoring import PairScore, score_pair


@dataclass
class CandidateGroup:
    """A proposed cluster of duplicate listings requiring human review."""

    group_id: str
    member_indices: List[int]
    member_listing_ids: List[str]
    band: str  # 'High', 'Medium', 'Low'
    avg_score: float
    min_pair_score: float
    suggested_canonical_id: str
    status: str = "pending"  # 'pending', 'approved', 'rejected', 'partial'
    warning_flags: List[str] = field(default_factory=list)
    pair_scores: List[PairScore] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert group to serializable dictionary."""
        return {
            "group_id": self.group_id,
            "member_indices": self.member_indices,
            "member_listing_ids": self.member_listing_ids,
            "band": self.band,
            "avg_score": round(self.avg_score, 4),
            "min_pair_score": round(self.min_pair_score, 4),
            "suggested_canonical_id": self.suggested_canonical_id,
            "status": self.status,
            "warning_flags": self.warning_flags,
            "size": len(self.member_listing_ids),
        }


def compute_listing_completeness(row: Dict[str, Any]) -> int:
    """Calculate completeness score as count of non-null, valid attributes.

    Per user amendment 5: completeness = count of non-null attributes.
    """
    score = 0
    # Title
    if row.get("title_clean") or row.get("title"):
        score += 1
    # Brand
    if row.get("brand_std"):
        score += 1
    # Category
    cat = row.get("category_std")
    if cat and cat != "Uncategorised":
        score += 1
    # Valid GTIN
    if row.get("gtin_status") == "valid":
        score += 2
    # Parsed Quantity
    if pd.notna(row.get("total_qty_base")) and float(row.get("total_qty_base") or 0) > 0:
        score += 1
    # Price
    if pd.notna(row.get("price_inr")):
        score += 1
    # Description
    desc = str(row.get("description", "") or "").strip()
    if desc and desc.lower() not in ("nan", "none", "null"):
        score += 1
    # SKU
    if row.get("sku_std") or row.get("sku"):
        score += 1
    # Sales history
    if int(row.get("units_sold_30d", 0) or 0) > 0:
        score += 1

    return score


def select_suggested_canonical(
    member_indices: List[int],
    df_or_records: Any,
) -> str:
    """Select the golden record with the highest completeness score.

    Ties broken deterministically by listing_id.
    """
    candidates = []
    if isinstance(df_or_records, list):
        records = df_or_records
    else:
        records = df_or_records.to_dict(orient="records")

    for idx in member_indices:
        row = records[idx]
        lid = str(row.get("listing_id", f"LST-{idx}"))
        c_score = compute_listing_completeness(row)
        candidates.append((c_score, lid))

    # Sort descending by completeness score, ascending by listing_id (tie-break)
    candidates.sort(key=lambda x: (-x[0], x[1]))
    return candidates[0][1]


def _build_connected_components(
    pairs: List[PairScore],
    threshold: float,
) -> List[Set[int]]:
    """Build connected components from pairs passing threshold."""
    adj = defaultdict(set)
    for p in pairs:
        if not p.vetoed and p.final_score >= threshold:
            adj[p.i].add(p.j)
            adj[p.j].add(p.i)

    visited = set()
    components = []

    for node in list(adj.keys()):
        if node not in visited:
            comp = set()
            queue = [node]
            visited.add(node)
            while queue:
                curr = queue.pop()
                comp.add(curr)
                for neighbor in adj[curr]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        queue.append(neighbor)
            if len(comp) > 1:
                components.append(comp)

    return components


def _split_component_hierarchical(
    indices: List[int],
    pair_score_dict: Dict[Tuple[int, int], PairScore],
    records: List[Dict[str, Any]],
    cfg: RulesConfig,
) -> List[List[int]]:
    """Split a component using average-linkage hierarchical clustering."""
    k = len(indices)
    if k <= 2:
        return [indices]

    # Construct distance matrix D where D_uv = 1.0 - S(u, v)
    D = np.zeros((k, k), dtype=float)

    for a_idx in range(k):
        for b_idx in range(a_idx + 1, k):
            idx_i, idx_j = min(indices[a_idx], indices[b_idx]), max(indices[a_idx], indices[b_idx])
            if (idx_i, idx_j) in pair_score_dict:
                score = pair_score_dict[(idx_i, idx_j)].final_score
            else:
                # Compute score on the fly if not in candidate pairs
                p_score = score_pair(records[idx_i], records[idx_j], i=idx_i, j=idx_j, config=cfg)
                score = p_score.final_score

            dist = max(0.0, 1.0 - score)
            D[a_idx, b_idx] = dist
            D[b_idx, a_idx] = dist

    # Condensed distance matrix for scipy
    condensed_dist = squareform(D)
    Z = linkage(condensed_dist, method="average")

    # Cut tree at distance threshold (ensures weak links below chain_min are split)
    cut_dist = min(1.0 - cfg.bands.low, 1.0 - (cfg.grouping.chain_min_pair_score + 0.10))
    if cut_dist <= 0:
        cut_dist = 0.35
    cluster_labels = fcluster(Z, t=cut_dist, criterion="distance")

    clusters_map = defaultdict(list)
    for pos, label in enumerate(cluster_labels):
        clusters_map[label].append(indices[pos])

    # Return sub-clusters with size >= 2
    return [sub for sub in clusters_map.values() if len(sub) >= 2]


def form_candidate_groups(
    df: pd.DataFrame,
    scored_pairs: List[PairScore],
    config: Optional[RulesConfig] = None,
) -> List[CandidateGroup]:
    """Partition scored candidate pairs into candidate duplicate groups."""
    cfg = config or load_rules_config()
    low_thresh = cfg.bands.low
    chain_min = cfg.grouping.chain_min_pair_score
    max_size = cfg.grouping.max_group_size

    # Lookup map for rapid pair retrieval
    pair_dict = {(min(p.i, p.j), max(p.i, p.j)): p for p in scored_pairs}
    records = df.to_dict(orient="records")

    # Step 1: Initial connected components
    raw_components = _build_connected_components(scored_pairs, threshold=low_thresh)

    final_clusters: List[Tuple[List[int], List[str]]] = []

    # Step 2: Apply Chaining Guard
    for comp in raw_components:
        comp_indices = sorted(list(comp))
        k = len(comp_indices)

        # Check internal min pair score and size
        min_internal_score = 1.0
        for a_pos in range(k):
            for b_pos in range(a_pos + 1, k):
                pair_key = (comp_indices[a_pos], comp_indices[b_pos])
                if pair_key in pair_dict:
                    min_internal_score = min(min_internal_score, pair_dict[pair_key].final_score)
                else:
                    # Missing edge in graph indicates transitive link
                    min_internal_score = min(min_internal_score, 0.0)

        warning_flags = []
        if min_internal_score < chain_min or k > max_size:
            # Transitive drift detected: split with average-linkage hierarchical clustering
            split_subs = _split_component_hierarchical(comp_indices, pair_dict, records, cfg)
            for sub in split_subs:
                final_clusters.append((sub, ["Chaining guard: hierarchical split applied"]))
        else:
            final_clusters.append((comp_indices, warning_flags))

    # Step 3: Instantiate CandidateGroup objects
    groups: List[CandidateGroup] = []

    for group_idx, (member_idxs, flags) in enumerate(final_clusters, start=1):
        member_idxs.sort()
        member_lids = [str(records[idx].get("listing_id", f"LST-{idx}")) for idx in member_idxs]

        # Calculate average and minimum internal pair scores
        pair_scores_list = []
        scores = []
        k = len(member_idxs)

        for a_pos in range(k):
            for b_pos in range(a_pos + 1, k):
                pair_key = (member_idxs[a_pos], member_idxs[b_pos])
                if pair_key in pair_dict:
                    p = pair_dict[pair_key]
                else:
                    p = score_pair(
                        records[member_idxs[a_pos]],
                        records[member_idxs[b_pos]],
                        i=member_idxs[a_pos],
                        j=member_idxs[b_pos],
                        config=cfg,
                    )
                pair_scores_list.append(p)
                scores.append(p.final_score)

        avg_score = float(np.mean(scores)) if scores else 0.0
        min_score = float(np.min(scores)) if scores else 0.0

        # Assign confidence band based on group average score
        if avg_score >= cfg.bands.high:
            band = "High"
        elif avg_score >= cfg.bands.medium:
            band = "Medium"
        else:
            band = "Low"

        # Golden record selection
        canonical_id = select_suggested_canonical(member_idxs, records)

        groups.append(
            CandidateGroup(
                group_id=f"GRP-{group_idx:04d}",
                member_indices=member_idxs,
                member_listing_ids=member_lids,
                band=band,
                avg_score=round(avg_score, 4),
                min_pair_score=round(min_score, 4),
                suggested_canonical_id=canonical_id,
                warning_flags=flags,
                pair_scores=pair_scores_list,
            )
        )

    # Sort groups by descending average score
    groups.sort(key=lambda g: (-g.avg_score, -len(g.member_indices)))
    return groups
