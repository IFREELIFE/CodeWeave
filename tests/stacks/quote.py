"""Call the actual Rust cdylib from an independent Python process."""
from ctypes import CDLL, Structure, c_int32, c_int64, c_uint32
from pathlib import Path
import sys


class Quote(Structure):
    _fields_ = [("cents", c_int64), ("status", c_int32)]


library = CDLL(str(Path(sys.argv[1]).resolve(strict=True)))
library.quote.argtypes = [c_int64, c_uint32]
library.quote.restype = Quote


def query(price, count):
    value = library.quote(price, count)
    return value.cents, value.status


def verify(condition, label):
    if not condition:
        raise AssertionError("violation/" + label)
    print("ok/" + label)


verify(query(8, 3) == (24, 0) and query(0, 1) == (0, 0), "ffi")
verify(query(3, 0) == (0, 1) and query(-1, 1) == (0, 1), "invalid")
verify(query(2**63 - 1, 1) == (2**63 - 1, 0) and query(2**62, 2) == (0, 2), "overflow")
