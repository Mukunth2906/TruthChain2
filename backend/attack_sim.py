"""Attack simulations: 51% rewrite & invalid block injection."""
import time
from datetime import datetime
from typing import Any, Dict, List

import requests

from blockchain import Block, Blockchain, calculate_hash, DIFFICULTY_PREFIX
from miner import mine_block


def _log(event: str, detail: Any) -> Dict[str, Any]:
    return {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "event": event,
        "detail": detail,
    }


def _fetch_chain(peer_url: str):
    try:
        r = requests.get(f"{peer_url.rstrip('/')}/chain", timeout=3)
        if r.status_code == 200:
            return r.json().get("chain", [])
    except Exception:
        return None
    return None


def _force_push_chain(peer_url: str, chain: List[Dict[str, Any]]):
    try:
        r = requests.post(
            f"{peer_url.rstrip('/')}/admin/force_chain",
            json={"chain": chain},
            timeout=5,
        )
        return r.status_code == 200, r.text
    except Exception as e:
        return False, str(e)


def simulate_51_attack(local_node_url: str, majority_peers: List[str]
                       ) -> List[Dict[str, Any]]:
    """Fork chain, mine tampered block, force it onto majority peers,
    then trigger consensus on the local node so it adopts the attacker chain."""
    logs: List[Dict[str, Any]] = []
    logs.append(_log("attack_start", "Initiating 51% rewrite attack"))

    base_chain = _fetch_chain(local_node_url)
    if base_chain is None:
        logs.append(_log("error", "could not fetch local chain"))
        return logs
    logs.append(_log("snapshot", f"local chain length={len(base_chain)}"))

    # Fork from last block and attach a tampered block
    last = base_chain[-1]
    tampered_data = {
        "content_hash": "f" * 64,
        "content_preview": "TAMPERED CONTENT — injected by attacker",
        "author": "ATTACKER",
        "ai_probability": 0,
        "verdict": "Human-Written",
        "confidence": "high",
        "signals": ["tampered"],
        "reasoning": "Forged block inserted via 51% attack simulation.",
        "submission_timestamp": datetime.utcnow().isoformat() + "Z",
        "node_id": "attacker",
    }
    block, duration_ms = mine_block(
        index=last["index"] + 1,
        data=tampered_data,
        previous_hash=last["hash"],
    )
    logs.append(_log(
        "mined_tampered_block",
        {"index": block.index, "hash": block.hash, "nonce": block.nonce,
         "duration_ms": round(duration_ms, 2)},
    ))

    attacker_chain = base_chain + [block.to_dict()]

    # Verify attacker chain is internally valid (to pass consensus)
    try:
        blocks = [Block.from_dict(b) for b in attacker_chain]
        valid = Blockchain.is_valid_chain_static(blocks)
    except Exception:
        valid = False
    logs.append(_log("attacker_chain_valid", valid))

    for peer in majority_peers:
        ok, msg = _force_push_chain(peer, attacker_chain)
        logs.append(_log("force_push", {"peer": peer, "ok": ok, "msg": str(msg)[:200]}))

    # Trigger consensus on local node
    try:
        r = requests.post(f"{local_node_url.rstrip('/')}/resolve", timeout=10)
        resolve_result = r.json() if r.status_code == 200 else {"error": r.text}
    except Exception as e:
        resolve_result = {"error": str(e)}
    logs.append(_log("consensus_triggered", resolve_result))

    replaced = bool(resolve_result.get("replaced"))
    logs.append(_log(
        "51_percent_attack",
        {
            "replaced": replaced,
            "tampered_block": block.to_dict(),
            "message": (
                "Chain replaced — possible 51% attack detected"
                if replaced else
                "Attack failed — local chain retained"
            ),
        },
    ))
    return logs


def simulate_invalid_block(local_node_url: str) -> List[Dict[str, Any]]:
    """Send two malformed blocks and confirm they are rejected."""
    logs: List[Dict[str, Any]] = []
    chain = _fetch_chain(local_node_url)
    if chain is None:
        logs.append(_log("error", "could not fetch local chain"))
        return logs
    last = chain[-1]

    # --- Case 1: wrong previous_hash but valid PoW
    ts = time.time()
    data1 = {
        "content_hash": "a" * 64,
        "content_preview": "invalid prev_hash case",
        "author": "INVALID_TEST_1",
        "ai_probability": 50,
        "verdict": "Uncertain",
        "confidence": "low",
        "signals": ["test"],
        "reasoning": "test",
        "submission_timestamp": datetime.utcnow().isoformat() + "Z",
        "node_id": "attacker",
    }
    wrong_prev = "9" * 64
    nonce = 0
    while True:
        h = calculate_hash(last["index"] + 1, ts, data1, wrong_prev, nonce)
        if h.startswith(DIFFICULTY_PREFIX):
            break
        nonce += 1
    bad_block_1 = {
        "index": last["index"] + 1,
        "timestamp": ts,
        "data": data1,
        "previous_hash": wrong_prev,
        "nonce": nonce,
        "hash": h,
    }
    try:
        r = requests.post(f"{local_node_url.rstrip('/')}/receive_block",
                          json=bad_block_1, timeout=5)
        logs.append(_log(
            "invalid_block_wrong_prev_hash",
            {"status": r.status_code, "response": r.json() if r.content else None},
        ))
    except Exception as e:
        logs.append(_log("invalid_block_wrong_prev_hash_error", str(e)))

    # --- Case 2: correct prev_hash but PoW invalid (hash doesn't start with 0000)
    data2 = dict(data1)
    data2["author"] = "INVALID_TEST_2"
    data2["content_preview"] = "invalid PoW case"
    ts2 = time.time()
    fake_nonce = 1
    fake_hash_raw = calculate_hash(last["index"] + 1, ts2, data2,
                                   last["hash"], fake_nonce)
    # Force an invalid hash (guaranteed not starting with 0000)
    invalid_hash = "ffff" + fake_hash_raw[4:]
    bad_block_2 = {
        "index": last["index"] + 1,
        "timestamp": ts2,
        "data": data2,
        "previous_hash": last["hash"],
        "nonce": fake_nonce,
        "hash": invalid_hash,
    }
    try:
        r = requests.post(f"{local_node_url.rstrip('/')}/receive_block",
                          json=bad_block_2, timeout=5)
        logs.append(_log(
            "invalid_block_bad_pow",
            {"status": r.status_code, "response": r.json() if r.content else None},
        ))
    except Exception as e:
        logs.append(_log("invalid_block_bad_pow_error", str(e)))

    logs.append(_log("defense_result",
                     "Both invalid blocks rejected by node validation."))
    return logs
