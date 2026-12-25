"""Decoder for KHR_meshopt_compression / EXT_meshopt_compression buffer views.

Reference implementation in plain Python (stdlib only). Port it line by line,
or in production link meshoptimizer (C++/WASM).
decode(src, count, stride, mode, filter) -> bytes of length count*stride
"""
import math
import struct


def _fail(msg):
    raise ValueError("meshopt: " + msg)


def decode(src, count, stride, mode, filt="NONE"):
    if mode == "ATTRIBUTES":
        out = _attributes(src, count, stride)
        return _FILTERS[filt](out, count, stride) if filt != "NONE" else bytes(out)
    if stride not in (2, 4):
        _fail("index stride must be 2 or 4")
    if mode == "TRIANGLES":
        idx = _triangles(src, count)
    elif mode == "INDICES":
        idx = _indices(src, count)
    else:
        _fail("unknown mode " + mode)
    mask = 0xFFFF if stride == 2 else 0xFFFFFFFF
    return struct.pack("<%d%s" % (count, "H" if stride == 2 else "I"), *[i & mask for i in idx])


# ---- mode 0: attributes -----------------------------------------------------

def _group(src, pos, bits):
    """16 deltas stored with `bits` per delta; all-ones is a sentinel -> full byte."""
    if bits == 0:
        return [0] * 16, pos
    if bits == 8:
        return list(src[pos:pos + 16]), pos + 16
    packed = src[pos:pos + 2 * bits]
    extra = pos + 2 * bits
    sentinel = (1 << bits) - 1
    out = []
    for i in range(16):
        byte = packed[i * bits // 8]
        if bits == 1:                      # LSB first
            v = (byte >> (i % 8)) & 1
        else:                              # MSB first for 2 and 4 bits
            v = (byte >> (8 - bits - (i * bits) % 8)) & sentinel
        if v == sentinel:
            v = src[extra]
            extra += 1
        out.append(v)
    return out, extra


def _attributes(src, count, stride):
    if not src or src[0] not in (0xA0, 0xA1):
        _fail("bad attribute header")
    if stride % 4 or not 4 <= stride <= 256:
        _fail("bad stride")
    version = src[0] & 0x0F
    tail = stride + (stride // 4 if version else 0)
    padded = max(tail, 24 if version else 32)
    data_end = len(src) - padded
    last = bytearray(src[len(src) - tail:len(src) - tail + stride])   # baseline element
    channels = list(src[len(src) - stride // 4:]) if version else [0] * (stride // 4)
    out = bytearray(count * stride)
    pos, done = 1, 0
    block_max = min((8192 // stride) & ~15, 256)
    while done < count:
        n = min(count - done, block_max)
        groups = (n + 15) // 16
        ctrl = [0] * (stride // 4)
        if version:
            ctrl = list(src[pos:pos + stride // 4])
            pos += stride // 4
        deltas = []
        for k in range(stride):
            mode = (ctrl[k // 4] >> ((k % 4) * 2)) & 3 if version else -1
            if mode == 2:                  # all zero
                col = [0] * (groups * 16)
            elif mode == 3:                # literal
                col = list(src[pos:pos + n]) + [0] * (groups * 16 - n)   # exactly n bytes stored
                pos += n
            else:
                table = {-1: (0, 2, 4, 8), 0: (0, 1, 2, 4), 1: (1, 2, 4, 8)}[mode]
                header = src[pos:pos + (groups + 3) // 4]
                pos += len(header)
                col = []
                for g in range(groups):
                    bits = table[(header[g // 4] >> ((g % 4) * 2)) & 3]
                    values, pos = _group(src, pos, bits)
                    col += values
            deltas.append(col)
        for c in range(stride // 4):
            kind, rot = channels[c] & 15, channels[c] >> 4
            k0 = c * 4
            width = {0: 1, 1: 2, 2: 4}.get(kind)
            if width is None or (kind < 2 and rot):
                _fail("bad channel mode")
            for k in range(k0, k0 + 4, width):
                prev = int.from_bytes(last[k:k + width], "little")
                mask = (1 << (8 * width)) - 1
                for i in range(n):
                    d = 0
                    for b in range(width):
                        d |= deltas[k + b][i] << (8 * b)
                    if kind == 2:          # undo rotation (rotate right by rot), then XOR
                        d = ((d >> rot) | (d << ((32 - rot) & 31))) & mask
                        prev ^= d
                    else:                  # zigzag delta, wrapping add
                        d = (~(d >> 1) if d & 1 else d >> 1) & mask
                        prev = (prev + d) & mask
                    at = (done + i) * stride + k
                    out[at:at + width] = prev.to_bytes(width, "little")
                last[k:k + width] = prev.to_bytes(width, "little")
        done += n
    if pos != data_end:
        _fail("stream length mismatch")
    return out


# ---- mode 1: triangles ------------------------------------------------------

def _varint(src, pos):
    v = 0
    for shift in range(0, 35, 7):
        b = src[pos]
        pos += 1
        v |= (b & 127) << shift
        if b < 128:
            break
    return v & 0xFFFFFFFF, pos


def _triangles(src, count):
    if not src or src[0] != 0xE1 or count % 3:
        _fail("bad triangle stream")
    codes = src[1:1 + count // 3]
    pos = 1 + count // 3
    aux = src[-16:]
    nxt = last = 0
    edges, verts, out = [], [], []     # FIFOs, newest first

    def explicit():
        nonlocal pos, last
        v, pos = _varint(src, pos)
        last = (last + (~(v >> 1) if v & 1 else v >> 1)) & 0xFFFFFFFF
        return last

    def push_e(a, b):
        edges.insert(0, (a, b))
        del edges[16:]

    def push_v(v):
        verts.insert(0, v)
        del verts[16:]

    for code in codes:
        hi, lo = code >> 4, code & 15
        if hi < 15:                    # reuse an edge
            a, b = edges[hi]
            if lo == 0:
                c, nxt = nxt, nxt + 1
                push_v(c)
            elif lo < 13:
                c = verts[lo]
            else:
                if lo == 15:
                    c = explicit()
                else:
                    c = last = (last - 1 if lo == 13 else last + 1) & 0xFFFFFFFF
                push_v(c)
            push_e(c, b)
            push_e(a, c)
        else:
            if lo < 14:
                zw = aux[lo]
                fa, z, w = 0, zw >> 4, zw & 15
            else:
                zw = src[pos]
                pos += 1
                if zw == 0:
                    nxt = 0
                fa, z, w = (0 if lo == 14 else 15), zw >> 4, zw & 15
            # `next` values are consumed in order a, b, c, before FIFO pushes
            if fa == 0:
                a, nxt = nxt, nxt + 1
            else:
                a = None
            if z == 0:
                b, nxt = nxt, nxt + 1
            elif z < 15 or lo < 14:
                b = verts[z - 1]
            else:
                b = None
            if w == 0:
                c, nxt = nxt, nxt + 1
            elif w < 15 or lo < 14:
                c = verts[w - 1]
            else:
                c = None
            if a is None:
                a = explicit()
            if b is None:
                b = explicit()
            if c is None:
                c = explicit()
            push_e(b, a)
            push_e(c, b)
            push_e(a, c)
            push_v(a)
            if z == 0 or (z == 15 and lo >= 14):
                push_v(b)
            if w == 0 or (w == 15 and lo >= 14):
                push_v(c)
        out += (a, b, c)
    if pos != len(src) - 16:
        _fail("stream length mismatch")
    return out


# ---- mode 2: index sequence -------------------------------------------------

def _indices(src, count):
    if not src or src[0] != 0xD1:
        _fail("bad index stream")
    pos, last, out = 1, [0, 0], []
    for _ in range(count):
        v, pos = _varint(src, pos)
        base = v & 1
        delta = ~(v >> 2) if v & 2 else v >> 2
        last[base] = (last[base] + delta) & 0xFFFFFFFF
        out.append(last[base])
    if pos != len(src) - 4:
        _fail("stream length mismatch")
    return out


# ---- filters ----------------------------------------------------------------

def _round(x):
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


def _oct(data, count, stride):
    fmt, top = ("<4b", 127) if stride == 4 else ("<4h", 32767)
    out = bytearray()
    for i in range(count):
        ix, iy, one, w = struct.unpack_from(fmt, data, i * stride)
        x, y = ix / one, iy / one
        z = 1.0 - abs(x) - abs(y)
        t = min(z, 0.0)
        x -= math.copysign(t, x)
        y -= math.copysign(t, y)
        s = top / math.sqrt(x * x + y * y + z * z)
        out += struct.pack(fmt, _round(x * s), _round(y * s), _round(z * s), w)
    return bytes(out)


def _quat(data, count, stride):
    out = bytearray()
    for i in range(count):
        v = struct.unpack_from("<4h", data, i * stride)
        scale = math.sqrt(0.5) / (v[3] | 3)
        x, y, z = (c * scale for c in v[:3])
        w = math.sqrt(max(0.0, 1.0 - x * x - y * y - z * z))
        big = v[3] & 3
        q = [0] * 4
        for k, c in enumerate((w, x, y, z)):
            q[(big + k) % 4] = _round(c * 32767.0)
        out += struct.pack("<4h", *q)
    return bytes(out)


def _exp(data, count, stride):
    n = count * stride // 4
    out = []
    for v in struct.unpack("<%di" % n, bytes(data)):
        e = v >> 24
        m = ((v & 0xFFFFFF) ^ 0x800000) - 0x800000
        out.append(math.ldexp(m, e))
    return struct.pack("<%df" % n, *out)


def _color(data, count, stride):
    u, s, top = ("<4B", "<4b", 255) if stride == 4 else ("<4H", "<4h", 65535)
    out = bytearray()
    for i in range(count):
        yv, _, _, a = struct.unpack_from(u, data, i * stride)
        _, co, cg, _ = struct.unpack_from(s, data, i * stride)
        full = (1 << a.bit_length()) - 1
        alpha = a & (full >> 1)
        alpha = (alpha << 1) | (alpha & 1)
        rgba = (yv + co - cg, yv + cg, yv - co - cg, alpha)
        out += struct.pack(u, *[_round(c * top / full) for c in rgba])
    return bytes(out)


_FILTERS = {"OCTAHEDRAL": _oct, "QUATERNION": _quat, "EXPONENTIAL": _exp, "COLOR": _color}
