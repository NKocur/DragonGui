"""Native byte-payload copying across the bytes-like inputs Python callers send.

The extension targets the 3.9 stable ABI, which has no direct Py_buffer access,
so non-bytes payloads go through a memoryview copy. These tests pin the accepted
inputs and the exact bytes that reach native memory. They need the compiled
extension and are skipped in pure-Python (dev fallback) runs.
"""

from __future__ import annotations

from array import array

import pytest

native = pytest.importorskip("dragongui._dragongui")


@pytest.fixture
def sender():
    return native._NativeCommandSender()


@pytest.mark.parametrize(
    "payload, expected",
    [
        (b"", b""),
        (b"\x00\x01\xfe\xff", b"\x00\x01\xfe\xff"),
        (bytearray(b"abc"), b"abc"),
        (memoryview(b"xyz"), b"xyz"),
        (memoryview(b""), b""),
        (memoryview(b"abc").cast("c"), b"abc"),
        (array("B", [1, 2, 255]), b"\x01\x02\xff"),
        (memoryview(array("i", [1, -1])).cast("B"), array("i", [1, -1]).tobytes()),
        # Multi-dimensional byte views flatten in C order.
        (memoryview(bytes(range(12))).cast("B", (3, 4)), bytes(range(12))),
        # Non-contiguous views are gathered.
        (memoryview(bytes(range(20)))[::2], bytes(range(0, 20, 2))),
    ],
    ids=[
        "empty-bytes",
        "bytes",
        "bytearray",
        "memoryview",
        "empty-memoryview",
        "char-format",
        "array-B",
        "cast-int-array",
        "2d-view",
        "strided-view",
    ],
)
def test_byte_payload_copies_exact_bytes(sender, payload, expected):
    assert sender._copy_bytes_for_test(payload) == expected


def test_large_payload_round_trips(sender):
    payload = bytearray(range(256)) * 4096  # 1 MiB
    view = memoryview(payload).cast("B")
    copied = sender._copy_bytes_for_test(view)
    assert copied == bytes(payload)
    # The source is not retained or mutated by the copy.
    payload[0] = 7
    assert copied[0] == 0


@pytest.mark.parametrize(
    "payload",
    [
        "not bytes",
        123,
        None,
        array("b", [1, 2]),  # signed bytes are not unsigned-byte payloads
        array("i", [1, 2]),  # wider items must be cast to "B" first
    ],
    ids=["str", "int", "none", "signed-bytes", "int-array"],
)
def test_byte_payload_rejects_non_unsigned_byte_inputs(sender, payload):
    with pytest.raises(TypeError, match="unsigned bytes"):
        sender._copy_bytes_for_test(payload)
