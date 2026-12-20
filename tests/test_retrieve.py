"""检索层纯逻辑单测：RRF 融合、配额、保送规则，不需要索引与 API。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.retrieve import Retriever, rrf_fuse  # noqa: E402


def test_rrf_prefers_chunk_in_both_lists():
    fused = rrf_fuse([["a", "b"], ["b", "c"]], k=60)
    assert fused["b"] > fused["a"] > fused["c"]


def test_cap_per_source_limits_each_doc():
    by_id = {
        "a": {"chunk_id": "a", "source": "doc1"},
        "b": {"chunk_id": "b", "source": "doc1"},
        "c": {"chunk_id": "c", "source": "doc1"},
        "d": {"chunk_id": "d", "source": "doc2"},
        "e": {"chunk_id": "e", "source": "doc3"},
    }
    picked = Retriever._cap_per_source(["a", "b", "c", "d", "e"], by_id, top_k=4, max_per_source=2)
    assert picked == ["a", "b", "d", "e"]


def test_cap_per_source_disabled_when_zero():
    by_id = {"a": {"chunk_id": "a", "source": "doc1"}, "b": {"chunk_id": "b", "source": "doc1"}}
    picked = Retriever._cap_per_source(["a", "b"], by_id, top_k=2, max_per_source=0)
    assert picked == ["a", "b"]


def test_guarantee_replaces_tail_and_keeps_size():
    picked = ["a", "b", "c", "d", "e"]
    out = Retriever._guarantee_route_top1(picked, ["x"], top_k=5)
    assert len(out) == 5
    assert out[-1] == "x"
    assert out[:4] == ["a", "b", "c", "d"]


def test_guarantee_noop_when_already_present():
    picked = ["a", "b"]
    assert Retriever._guarantee_route_top1(picked, ["a", "b"], top_k=2) == ["a", "b"]


def test_guarantee_handles_two_missing_tops():
    out = Retriever._guarantee_route_top1(["a", "b", "c"], ["x", "y"], top_k=3)
    assert out[-2:] == ["x", "y"] and len(out) == 3
    assert Retriever._guarantee_route_top1(["a"], ["x"], top_k=0) == ["a"]
