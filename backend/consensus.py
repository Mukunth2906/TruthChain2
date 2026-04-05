"""Nakamoto longest-valid-chain consensus."""
import time
from typing import List, Tuple, Dict, Any

import requests

from blockchain import Block, Blockchain


def fetch_peer_chain(peer_url: str, timeout: float = 3.0):
    try:
        r = requests.get(f"{peer_url.rstrip('/')}/chain", timeout=timeout)
        if r.status_code == 200:
            return r.json()
    except Exception:
        return None
    return None


def resolve_consensus(local_chain: Blockchain, peers: List[str]
                      ) -> Tuple[bool, str, Dict[str, Any], int, float]:
    """Return (replaced, reason, winning_chain_dict, responding_peers, duration_ms)."""
    start = time.time()
    best_chain = local_chain.to_list()
    best_len = len(best_chain)
    replaced = False
    reason = "local chain already longest"
    responding = 0

    for peer in peers:
        payload = fetch_peer_chain(peer)
        if payload is None:
            continue
        responding += 1
        peer_chain_raw = payload.get("chain", [])
        if not isinstance(peer_chain_raw, list) or len(peer_chain_raw) <= best_len:
            continue
        try:
            peer_blocks = [Block.from_dict(b) for b in peer_chain_raw]
        except Exception:
            continue
        if not Blockchain.is_valid_chain_static(peer_blocks):
            continue
        best_chain = peer_chain_raw
        best_len = len(peer_chain_raw)
        replaced = True
        reason = f"adopted longer valid chain from {peer} (length={best_len})"

    if replaced:
        local_chain.replace_chain(best_chain)

    duration_ms = (time.time() - start) * 1000.0
    return replaced, reason, {"chain": best_chain, "length": best_len}, responding, duration_ms
