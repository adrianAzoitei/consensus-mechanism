from dataclasses import dataclass
from enum import Enum
import struct


class OpType(Enum):
    SET = 1
    GET = 2
    DELETE = 3


@dataclass
class Operation:
    op: OpType
    value: int | None

    def serialize(self) -> bytes:
        return b"".join([struct.pack("<I", 4), struct.pack("<I", self.value)])
