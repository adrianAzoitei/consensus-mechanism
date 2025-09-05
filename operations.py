from dataclasses import dataclass
from enum import IntEnum
import struct


class OpType(IntEnum):
    HB = 0
    CANDIDATE = 1
    VOTE = 2
    SET = 3
    GET = 4
    DELETE = 5


@dataclass
class Operation:
    op: OpType
    server_id: int
    value: int | None

    def serialize(self) -> bytes:
        # TODO: make syze dynamic based on payload size (4 bytes header still)
        if self.value:
            return b"".join(
                [
                    struct.pack("<I", 6),  # size header
                    struct.pack("<b", self.server_id),  # server id header
                    struct.pack("<I", self.value),  # value
                    struct.pack("<b", self.op.value),  # method
                ]
            )
        return b"".join(
            [
                struct.pack("<I", 2),  # size header
                struct.pack("<b", self.server_id),  # server id header
                struct.pack("<b", self.op.value),  # method
            ]
        )
