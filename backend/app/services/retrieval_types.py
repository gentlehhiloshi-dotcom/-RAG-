"""检索结果数据结构。"""

from dataclasses import dataclass


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    filename: str
    chunk_index: int
    score: float
    filename_hit: bool = False

