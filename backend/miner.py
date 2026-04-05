"""Proof-of-Work miner for TruthChain."""
import time
import threading
from typing import Dict, Any, Tuple, Optional

from blockchain import Block, calculate_hash, DIFFICULTY_PREFIX


def mine_block(index: int, data: Dict[str, Any], previous_hash: str,
               cancel_event: Optional[threading.Event] = None
               ) -> Tuple[Optional[Block], float]:
    """Mine a block until hash starts with DIFFICULTY_PREFIX.

    Returns (block, duration_ms). block is None if cancelled.
    """
    timestamp = time.time()
    nonce = 0
    start = time.time()
    while True:
        if cancel_event is not None and cancel_event.is_set():
            return None, (time.time() - start) * 1000.0
        h = calculate_hash(index, timestamp, data, previous_hash, nonce)
        if h.startswith(DIFFICULTY_PREFIX):
            duration_ms = (time.time() - start) * 1000.0
            block = Block(index=index, timestamp=timestamp, data=data,
                          previous_hash=previous_hash, nonce=nonce, hash=h)
            return block, duration_ms
        nonce += 1
