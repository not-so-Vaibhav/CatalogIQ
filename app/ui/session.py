"""Session state management and dataset initialization for CatalogIQ."""

import pandas as pd
import streamlit as st

from catalogiq.blocking import generate_candidate_pairs
from catalogiq.config import get_project_root, load_rules_config
from catalogiq.grouping import form_candidate_groups
from catalogiq.ingest import load_listings_csv
from catalogiq.scoring import score_candidate_pairs
from catalogiq.standardize import standardize_dataframe
from catalogiq.store import init_db


def init_session_state():
    """Ensure baseline session state keys exist."""
    root = get_project_root()
    if "db_initialized" not in st.session_state:
        init_db()
        st.session_state["db_initialized"] = True

    if "dataset_name" not in st.session_state:
        st.session_state["dataset_name"] = "Dev Set (Seed 42)"

    if "dataset_id" not in st.session_state:
        import uuid

        st.session_state["dataset_id"] = f"run_{uuid.uuid4().hex[:8]}"

    if "df_raw" not in st.session_state:
        default_raw = root / "data" / "raw" / "listings.csv"
        if default_raw.exists():
            st.session_state["df_raw"] = load_listings_csv(default_raw)
        else:
            st.session_state["df_raw"] = None

    if "df_gt" not in st.session_state:
        gt_path = root / "data" / "raw" / "ground_truth.csv"
        if gt_path.exists():
            st.session_state["df_gt"] = pd.read_csv(gt_path)
        else:
            st.session_state["df_gt"] = None

    if "df_meta" not in st.session_state:
        meta_path = root / "data" / "raw" / "ground_truth_meta.csv"
        if meta_path.exists():
            st.session_state["df_meta"] = pd.read_csv(meta_path)
        else:
            st.session_state["df_meta"] = None

    if "df_std" not in st.session_state:
        std_path = root / "data" / "processed" / "listings_std.csv"
        if std_path.exists():
            st.session_state["df_std"] = pd.read_csv(std_path)
        elif st.session_state["df_raw"] is not None:
            st.session_state["df_std"] = standardize_dataframe(st.session_state["df_raw"])
        else:
            st.session_state["df_std"] = None

    if "candidate_groups" not in st.session_state:
        st.session_state["candidate_groups"] = None

    if "pipeline_stage" not in st.session_state:
        st.session_state["pipeline_stage"] = 1


def reset_derived_state():
    """Clear cached candidate groups and search indexes when switching datasets."""
    st.session_state["candidate_groups"] = None
    st.session_state["search_engine_projected"] = None
    st.session_state["search_engine_realized"] = None


def load_candidate_groups_if_needed():
    """Compute or load candidate groups strictly matching the active dataset."""
    if st.session_state.get("candidate_groups") is not None:
        return st.session_state["candidate_groups"]

    df_std = st.session_state.get("df_std")
    if df_std is None or len(df_std) == 0:
        st.session_state["candidate_groups"] = []
        return []

    dataset_name = st.session_state.get("dataset_name", "")
    root = get_project_root()
    cache_file = root / "data" / "processed" / "candidate_groups.pkl"

    # Only use the precomputed Seed-42 pickle when the active dataset actually IS Dev Set (Seed 42)
    # and its listing IDs match the cached groups.
    if dataset_name == "Dev Set (Seed 42)" and cache_file.exists():
        import pickle

        with open(cache_file, "rb") as f:
            cached_groups = pickle.load(f)

        valid_ids = set(df_std["listing_id"].astype(str)) if "listing_id" in df_std.columns else set()
        if cached_groups and all(
            str(lid) in valid_ids for lid in cached_groups[0].member_listing_ids
        ):
            st.session_state["candidate_groups"] = cached_groups
            return cached_groups

    # Compute fresh candidate groups directly on the active dataset
    cfg = load_rules_config()
    c_pairs, _ = generate_candidate_pairs(df_std)
    scored_pairs = score_candidate_pairs(df_std, c_pairs, config=cfg)
    groups = form_candidate_groups(df_std, scored_pairs, config=cfg)
    st.session_state["candidate_groups"] = groups
    return groups


def get_active_decisions_map():
    """Return dictionary of group_id -> decision from SQLite scoped to active dataset."""
    from catalogiq.store import get_all_decisions

    dataset_id = st.session_state.get("dataset_id")
    decisions = get_all_decisions(dataset_id=dataset_id)
    return {d["group_id"]: d for d in decisions}


def get_consolidated_catalogue(projected: bool = False):
    """Retrieve or build consolidated canonical catalogue."""
    from catalogiq.merge import consolidate_catalogue

    df_std = st.session_state.get("df_std")
    if df_std is None or len(df_std) == 0:
        return []

    groups = load_candidate_groups_if_needed()
    group_map = {g.group_id: g for g in groups}

    if projected:
        # Include all High confidence groups plus any approved
        dec_map = get_active_decisions_map()
        target_groups = []
        for g in groups:
            dec = dec_map.get(g.group_id)
            if dec and dec["status"] == "approved":
                target_groups.append(g)
            elif (not dec or dec["status"] == "pending") and g.band == "High":
                target_groups.append(g)
    else:
        # Realized decisions only
        dec_map = get_active_decisions_map()
        approved_ids = {gid for gid, d in dec_map.items() if d.get("status") == "approved"}
        target_groups = [group_map[gid] for gid in approved_ids if gid in group_map]

    canonical_prods, _ = consolidate_catalogue(df_std, target_groups)
    return canonical_prods


def get_search_engine(projected: bool = True):
    """Return initialized ProductSearchEngine indexed over consolidated catalogue."""
    from catalogiq.search import ProductSearchEngine

    cache_key = "search_engine_projected" if projected else "search_engine_realized"
    if cache_key in st.session_state and st.session_state[cache_key] is not None:
        return st.session_state[cache_key]

    df_std = st.session_state.get("df_std")
    canonical_prods = get_consolidated_catalogue(projected=projected)
    engine = ProductSearchEngine()
    engine.index_catalogue(canonical_prods, df_listings=df_std)
    st.session_state[cache_key] = engine
    return engine
