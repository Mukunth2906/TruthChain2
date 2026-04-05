"""TruthChain blockchain core: Block, Blockchain, hashing, validation, persistence."""
import hashlib
import json
import os
import time
import threading
from typing import List, Dict, Any, Optional


DIFFICULTY_PREFIX = "0000"


def calculate_hash(index: int, timestamp: float, data: Dict[str, Any],
                   previous_hash: str, nonce: int) -> str:
    """Deterministic SHA-256 of block contents."""
    payload = json.dumps(
        {
            "index": index,
            "timestamp": timestamp,
            "data": data,
            "previous_hash": previous_hash,
            "nonce": nonce,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class Block:
    def __init__(self, index: int, timestamp: float, data: Dict[str, Any],
                 previous_hash: str, nonce: int = 0, hash: Optional[str] = None):
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = hash or calculate_hash(index, timestamp, data, previous_hash, nonce)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Block":
        return cls(
            index=d["index"],
            timestamp=d["timestamp"],
            data=d["data"],
            previous_hash=d["previous_hash"],
            nonce=d["nonce"],
            hash=d["hash"],
        )

    def recompute_hash(self) -> str:
        return calculate_hash(self.index, self.timestamp, self.data,
                              self.previous_hash, self.nonce)


class Blockchain:
    def __init__(self, storage_path: str):
        self.storage_path = storage_path
        self.chain: List[Block] = []
        self.lock = threading.Lock()
        if os.path.exists(storage_path):
            try:
                self._load()
            except Exception:
                self.chain = []
        if not self.chain:
            self._create_genesis()
            self._save()

    def _create_genesis(self) -> None:
        genesis_data = {"message": "TruthChain Genesis Block"}
        genesis = Block(
            index=0,
            timestamp=0.0,
            data=genesis_data,
            previous_hash="0" * 64,
            nonce=0,
        )
        self.chain = [genesis]

    def _save(self) -> None:
        tmp = self.storage_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump([b.to_dict() for b in self.chain], f, indent=2)
        os.replace(tmp, self.storage_path)

    def _load(self) -> None:
        with open(self.storage_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        self.chain = [Block.from_dict(b) for b in raw]

    def get_last_block(self) -> Block:
        return self.chain[-1]

    def to_list(self) -> List[Dict[str, Any]]:
        return [b.to_dict() for b in self.chain]

    def add_block(self, block: Block) -> bool:
        """Validate and append a single block under lock."""
        with self.lock:
            last = self.chain[-1]
            if block.index != last.index + 1:
                return False
            if block.previous_hash != last.hash:
                return False
            if not block.hash.startswith(DIFFICULTY_PREFIX):
                return False
            if block.recompute_hash() != block.hash:
                return False
            self.chain.append(block)
            self._save()
            return True

    def replace_chain(self, new_chain_dicts: List[Dict[str, Any]]) -> bool:
        """Replace with validated external chain (under lock)."""
        new_chain = [Block.from_dict(b) for b in new_chain_dicts]
        if not Blockchain.is_valid_chain_static(new_chain):
            return False
        with self.lock:
            if len(new_chain) <= len(self.chain):
                return False
            self.chain = new_chain
            self._save()
            return True

    @staticmethod
    def is_valid_chain_static(chain: List[Block]) -> bool:
        if not chain:
            return False
        # Genesis check
        g = chain[0]
        if g.index != 0 or g.previous_hash != "0" * 64:
            return False
        if g.recompute_hash() != g.hash:
            return False
        for i in range(1, len(chain)):
            cur = chain[i]
            prev = chain[i - 1]
            if cur.index != prev.index + 1:
                return False
            if cur.previous_hash != prev.hash:
                return False
            if not cur.hash.startswith(DIFFICULTY_PREFIX):
                return False
            if cur.recompute_hash() != cur.hash:
                return False
        return True

    def is_valid_chain(self) -> bool:
        return Blockchain.is_valid_chain_static(self.chain)
