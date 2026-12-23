"""Process-local mesh stream index. No serialized cache or unauthenticated reads."""
from hashlib import sha256
from pathlib import Path
import os
import re

from scripts.gt_particle108_source_pixel_parity import regular_open, MAX_BYTES, MAX_PAYLOAD

BLOCK = 256 * 1024


def stamp(stream):
    st = os.fstat(stream.fileno())
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_nlink)


class MeshRanges:
    def __init__(self):
        self.entries = {}
        self.bytes_read = 0

    def _block(self, stream, length):
        data = stream.read(length)
        self.bytes_read += len(data)
        if len(data) != length:
            raise ValueError("mesh_short_read")
        return data

    def _scan(self, path, pin):
        stream, size = regular_open(path)
        with stream:
            before = stamp(stream)
            if size != pin[0]:
                raise ValueError("mesh_provider_length")
            digest = sha256()
            pieces = []
            for pos in range(0, size, BLOCK):
                data = self._block(stream, min(BLOCK, size - pos))
                digest.update(data)
                pieces.append(sha256(data).digest())
            if stream.read(1) or stamp(stream) != before or digest.hexdigest() != pin[1]:
                raise ValueError("mesh_provider_changed")
            return pin, before, tuple(pieces)

    def read(self, path, pin, offset, length):
        if (type(pin) is not tuple or len(pin) != 2 or type(pin[0]) is not int
                or not 0 < pin[0] <= MAX_BYTES or type(pin[1]) is not str
                or not re.fullmatch("[0-9a-f]{64}", pin[1])
                or type(offset) is not int or type(length) is not int
                or offset < 0 or not 0 < length <= MAX_PAYLOAD or offset + length > pin[0]):
            raise ValueError("mesh_range")
        path = Path(path).absolute()
        if path not in self.entries:
            self.entries[path] = self._scan(path, pin)
        expected, identity, blocks = self.entries[path]
        stream, size = regular_open(path)
        with stream:
            if expected != pin or size != pin[0] or stamp(stream) != identity:
                raise ValueError("mesh_identity")
            start = offset // BLOCK * BLOCK
            stream.seek(start)
            parts = []
            for pos in range(start, offset + length, BLOCK):
                data = self._block(stream, min(BLOCK, size - pos))
                if sha256(data).digest() != blocks[pos // BLOCK]:
                    raise ValueError("mesh_block_changed")
                parts.append(data[max(0, offset-pos):offset+length-pos])
            if stamp(stream) != identity:
                raise ValueError("mesh_mutation")
        result = b"".join(parts)
        if len(result) != length:
            raise ValueError("mesh_capture_length")
        return result

    def finish(self):
        for path, entry in self.entries.items():
            if self._scan(path, entry[0]) != entry:
                raise ValueError("mesh_final_identity")
