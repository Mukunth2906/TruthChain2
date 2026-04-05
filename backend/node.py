"""TruthChain FastAPI node. One instance per port."""
import hashlib
import os
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from blockchain import Block, Blockchain, DIFFICULTY_PREFIX
from miner import mine_block
from ai_detector import detect_ai_content
from performance import MetricsStore
from consensus import resolve_consensus
from attack_sim import simulate_51_attack, simulate_invalid_block


load_dotenv()

NODE_PORT = int(os.getenv("NODE_PORT", "8001"))
PEERS_RAW = os.getenv("PEERS", "")
PEERS: List[str] = [p.strip() for p in PEERS_RAW.split(",") if p.strip()]
NODE_ID = f"node_{NODE_PORT}"

CHAIN_PATH = f"chain_{NODE_PORT}.json"
METRICS_PATH = f"metrics_{NODE_PORT}.json"

blockchain = Blockchain(CHAIN_PATH)
metrics = MetricsStore(METRICS_PATH)

# Mining coordination
mining_lock = threading.Lock()
mining_cancel = threading.Event()

app = FastAPI(title=f"TruthChain Node {NODE_PORT}")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------- Schemas --------

class SubmitRequest(BaseModel):
    content: str = Field(..., min_length=1)
    author: str = Field(..., min_length=1)


class BlockModel(BaseModel):
    index: int
    timestamp: float
    data: Dict[str, Any]
    previous_hash: str
    nonce: int
    hash: str


class ForceChainModel(BaseModel):
    chain: List[Dict[str, Any]]


# -------- Helpers --------

def broadcast_block(block: Block) -> float:
    """POST /receive_block to all peers. Returns max delay ms."""
    start = time.time()
    max_delay = 0.0
    for peer in PEERS:
        t0 = time.time()
        try:
            requests.post(
                f"{peer.rstrip('/')}/receive_block",
                json=block.to_dict(),
                timeout=3,
            )
        except Exception:
            pass
        delay = (time.time() - t0) * 1000.0
        if delay > max_delay:
            max_delay = delay
    _ = start  # silence unused
    return max_delay


# -------- Endpoints --------

@app.get("/")
def root():
    return {"node": NODE_ID, "port": NODE_PORT, "peers": PEERS,
            "chain_length": len(blockchain.chain)}


@app.post("/submit")
def submit(req: SubmitRequest):
    content = req.content
    author = req.author

    ai_result = detect_ai_content(content)
    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    preview = content[:120]

    block_data = {
        "content_hash": content_hash,
        "content_preview": preview,
        "author": author,
        "ai_probability": ai_result["ai_probability"],
        "verdict": ai_result["verdict"],
        "confidence": ai_result["confidence"],
        "signals": ai_result["signals"],
        "reasoning": ai_result["reasoning"],
        "submission_timestamp": datetime.utcnow().isoformat() + "Z",
        "node_id": NODE_ID,
    }

    # Mine under lock so two /submit calls don't fight the same index
    with mining_lock:
        mining_cancel.clear()
        last = blockchain.get_last_block()
        new_index = last.index + 1
        block, duration_ms = mine_block(
            index=new_index,
            data=block_data,
            previous_hash=last.hash,
            cancel_event=mining_cancel,
        )
        if block is None:
            raise HTTPException(status_code=409, detail="Mining cancelled by peer block")

        if not blockchain.add_block(block):
            raise HTTPException(status_code=500, detail="Failed to append mined block locally")

        metrics.append_block_time(block.index, duration_ms)

        # Broadcast
        delay_ms = broadcast_block(block)
        metrics.append_network_delay(block.index, delay_ms)

    return {
        "status": "ok",
        "ai_detection": ai_result,
        "block": block.to_dict(),
        "mining_duration_ms": round(duration_ms, 3),
        "network_delay_ms": round(delay_ms, 3),
    }


@app.get("/chain")
def get_chain():
    return {"chain": blockchain.to_list(), "length": len(blockchain.chain),
            "node_id": NODE_ID}


@app.get("/block/{index}")
def get_block(index: int):
    if index < 0 or index >= len(blockchain.chain):
        raise HTTPException(status_code=404, detail="Block not found")
    return blockchain.chain[index].to_dict()


@app.post("/receive_block")
def receive_block(block: BlockModel):
    new_block = Block(
        index=block.index,
        timestamp=block.timestamp,
        data=block.data,
        previous_hash=block.previous_hash,
        nonce=block.nonce,
        hash=block.hash,
    )

    # Validation order with specific reasons
    if not new_block.hash.startswith(DIFFICULTY_PREFIX):
        raise HTTPException(
            status_code=400,
            detail={"error": "Invalid block rejected",
                    "reason": "proof-of-work invalid: hash does not meet difficulty"},
        )
    if new_block.recompute_hash() != new_block.hash:
        raise HTTPException(
            status_code=400,
            detail={"error": "Invalid block rejected",
                    "reason": "hash does not match block contents"},
        )
    last = blockchain.get_last_block()
    if new_block.index != last.index + 1:
        raise HTTPException(
            status_code=400,
            detail={"error": "Invalid block rejected",
                    "reason": f"index mismatch (expected {last.index + 1})"},
        )
    if new_block.previous_hash != last.hash:
        raise HTTPException(
            status_code=400,
            detail={"error": "Invalid block rejected",
                    "reason": "previous_hash does not match current tip"},
        )

    if not blockchain.add_block(new_block):
        raise HTTPException(
            status_code=400,
            detail={"error": "Invalid block rejected",
                    "reason": "failed to append (concurrent update?)"},
        )

    # Cancel any in-progress mining — a peer won this round
    mining_cancel.set()
    return {"status": "accepted", "index": new_block.index, "hash": new_block.hash}


@app.post("/resolve")
def resolve():
    start = time.time()
    replaced, reason, winning, responding, duration_ms = resolve_consensus(
        blockchain, PEERS
    )
    # Scalability bucket: how many peers responded (1..len(PEERS))
    if responding > 0:
        metrics.append_scalability(responding, duration_ms)
    _ = start
    return {
        "replaced": replaced,
        "reason": reason,
        "chain": winning["chain"],
        "length": winning["length"],
        "responding_peers": responding,
        "duration_ms": round(duration_ms, 3),
    }


@app.get("/peers")
def peers_status():
    out = []
    # Include self first
    self_last = blockchain.get_last_block()
    out.append({
        "port": NODE_PORT,
        "url": f"http://localhost:{NODE_PORT}",
        "status": "online",
        "chain_length": len(blockchain.chain),
        "last_block_hash": self_last.hash,
        "self": True,
    })
    for peer in PEERS:
        entry: Dict[str, Any] = {"url": peer, "self": False}
        try:
            port = int(peer.rsplit(":", 1)[-1].split("/")[0])
        except Exception:
            port = 0
        entry["port"] = port
        try:
            r = requests.get(f"{peer.rstrip('/')}/chain", timeout=3)
            if r.status_code == 200:
                payload = r.json()
                chain = payload.get("chain", [])
                entry["status"] = "online"
                entry["chain_length"] = len(chain)
                entry["last_block_hash"] = chain[-1]["hash"] if chain else None
            else:
                entry.update({"status": "offline", "chain_length": 0,
                              "last_block_hash": None})
        except Exception:
            entry.update({"status": "offline", "chain_length": 0,
                          "last_block_hash": None})
        out.append(entry)
    return out


@app.get("/metrics")
def get_metrics():
    return metrics.get_metrics()


@app.post("/simulate/attack")
def simulate_attack():
    local_url = f"http://localhost:{NODE_PORT}"
    logs = simulate_51_attack(local_url, PEERS)
    return {"logs": logs}


@app.post("/simulate/invalid_block")
def simulate_invalid():
    local_url = f"http://localhost:{NODE_PORT}"
    logs = simulate_invalid_block(local_url)
    return {"logs": logs}


# -------- Admin (used by attack sim to inject forked chain) --------

@app.post("/admin/force_chain")
def admin_force_chain(body: ForceChainModel):
    """Force-replace this node's chain (for attack simulation only).
    Still validates internal structure so we never store a corrupt chain."""
    try:
        blocks = [Block.from_dict(b) for b in body.chain]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"malformed chain: {e}")
    if not Blockchain.is_valid_chain_static(blocks):
        raise HTTPException(status_code=400,
                            detail="chain failed validation (PoW or linkage)")
    with blockchain.lock:
        blockchain.chain = blocks
        blockchain._save()
    return {"status": "forced", "length": len(blocks)}
