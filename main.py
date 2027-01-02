"""Exact word ladder distances for the make.fun per-file runner.

Uses 4-bit SWAR column-mask bidirectional BFS with 4-letter packed group masks,
compact unrolled length cascade, and an exact 1-bit fallback for L > 10.
"""

import gc
import posix
from binascii import unhexlify as _UH

gc.disable()

_FB = int.from_bytes
_M1_501 = _FB(b"\x01" + b"\x11" * 250, "big")
_AF501 = _M1_501 << 3
# Column-0 nibble bias: 9 - L for L < 9 (bit 3 set iff matches >= L - 1),
# 0 for L == 9, and 3 for L == 10 so matches in {9, 10} map to {12, 13}
# (the only sums with both bit 3 and bit 2 set, extracted via s & (s << 1)).
_B501 = [_M1_501 * (9 - L) if L < 9 else (_M1_501 * 3 if L == 10 else 0) for L in range(11)]
_ZPAD = [b"\x00" * s for s in range(12)]
# Partition a..z into 7 groups of up to 4 letters (keeping vowels grouped)
# so one translate + unhexlify builds up to 4 column letter masks together.
_INFO = [None] * 123
for _gi, _grp in enumerate(("aeio", "uy", "bcdf", "ghjk", "lmnp", "qrst", "vwxz")):
    _ba = bytearray(b"0" * 256)
    for _si, _ch in enumerate(_grp):
        _ba[ord(_ch)] = ord("1248"[_si])
    _bt = bytes(_ba)
    for _si, _ch in enumerate(_grp):
        _INFO[ord(_ch)] = (_gi, _si, _bt)

_BL = [None]
_BUF = bytearray()
_M = 0
_B = 0


def _grow_bl(ne):
    bl = _BL
    old_r = len(bl) >> 2
    tgt = max(ne, 501) if ne > 32 else ne
    bl.extend([None] * ((tgt << 2) + 1 - len(bl)))
    bit = 8 << (old_r << 2)
    for r in range(old_r, tgt):
        bl[(r + 1) << 2] = (-(r + 1), bit)
        bit <<= 4


def _g0(k, i, _uh=_UH, _fb=_FB, _I=_INFO):
    col, m, p = k
    ch = col[i]
    g, sh, tbl = _I[ch]
    if not (pk := p[g]):
        p[g] = pk = _fb(_uh(col.translate(tbl)), "big")
    m[ch] = v = ((pk >> sh if sh else pk) & _M) + _B
    return v


def _g1(k, i, _uh=_UH, _fb=_FB, _I=_INFO):
    col, m, p = k
    ch = col[i]
    g, sh, tbl = _I[ch]
    if not (pk := p[g]):
        p[g] = pk = _fb(_uh(col.translate(tbl)), "big")
    m[ch] = v = (pk >> sh if sh else pk) & _M
    return v


def _distance_long(start, mv, pos, stop, off, n, stride):
    """Exact 1-bit column-mask bidirectional BFS fallback for L > 10."""
    blk = bytearray(mv[pos:stop])
    blk += start
    t1 = [b"0" * c + b"1" + b"0" * (255 - c) for c in range(123)]
    cols = [(blk[j::stride], [None] * 123) for j in range(stride - 1)]
    front = 1 << (n - (off - pos) // stride)
    back = 1
    bs = 1
    full = (2 << n) - 1
    unseen = full ^ front ^ back
    steps = 0
    while front:
        if (w := front.bit_count()) > bs:
            front, back = back, front
            bs = w
        steps += 1
        layer = 0
        while front:
            b = front.bit_length()
            i = -b
            front ^= 1 << (b - 1)
            same = near = full
            for col, m in cols:
                ch = col[i]
                if (v := m[ch]) is None:
                    m[ch] = v = int(col.translate(t1[ch]), 2)
                near = same | (near & v)
                same &= v
            layer |= near
        if layer & back:
            return steps
        front = layer & unseen
        unseen ^= front
    return -1


def _distance(start, end, data, mv, pos, stop, n, stride):
    global _M, _B
    if start == end:
        return 0
    off = data.find(end + b"\n", pos, stop)
    if off < 0:
        return -1
    L = stride - 1
    if L == 1:
        return 1
    if L > 10:
        return _distance_long(start, mv, pos, stop, off, n, stride)

    ne = n + 1
    if len(_BL) <= (ne << 2):
        _grow_bl(ne)
    bl = _BL
    if ne == 501:
        _M = _M1_501; af = _AF501; _B = _B501[L]
    elif ne < 501:
        sh = (501 - ne) << 2
        _M = _M1_501 >> sh; af = _AF501 >> sh; _B = _B501[L] >> sh
    else:
        h = ne >> 1
        _M = _FB(b"\x01" + b"\x11" * h, "big") if (ne & 1) else _FB(b"\x11" * h, "big")
        af = _M << 3; _B = _M * (9 - L) if L < 9 else (_M * 3 if L == 10 else 0)

    front = 8 << ((n - (off - pos) // stride) << 2)
    back = 8
    unseen = af ^ front ^ back

    buf = _BUF
    buf.clear()
    if ne & 1:
        buf += _ZPAD[stride]
    buf += mv[pos:stop]
    buf += start

    cols = [(buf[j::stride], [0] * 123, [0] * 7) for j in range(L)]
    g1 = _g1
    g0 = _g0 if _B else g1
    bs = 1
    steps = 0

    k0, k1 = cols[0], cols[1]; c0, m0, _ = k0; c1, m1, _ = k1
    if L > 2: k2 = cols[2]; c2, m2, _ = k2
    if L > 3: k3 = cols[3]; c3, m3, _ = k3
    if L > 4: k4 = cols[4]; c4, m4, _ = k4
    if L > 5: k5 = cols[5]; c5, m5, _ = k5
    if L > 6: k6 = cols[6]; c6, m6, _ = k6
    if L > 7: k7 = cols[7]; c7, m7, _ = k7
    if L > 8: k8 = cols[8]; c8, m8, _ = k8
    if L > 9: k9 = cols[9]; c9, m9, _ = k9

    while front:
        if (w := front.bit_count()) > bs:
            front, back = back, front
            bs = w
        steps += 1
        layer = 0
        if L == 5:
            while front:
                i, bit = bl[front.bit_length()]; front ^= bit
                layer |= (m0[c0[i]] or g0(k0, i)) + (m1[c1[i]] or g1(k1, i)) + (m2[c2[i]] or g1(k2, i)) + (m3[c3[i]] or g1(k3, i)) + (m4[c4[i]] or g1(k4, i))
        elif L == 6:
            while front:
                i, bit = bl[front.bit_length()]; front ^= bit
                layer |= (m0[c0[i]] or g0(k0, i)) + (m1[c1[i]] or g1(k1, i)) + (m2[c2[i]] or g1(k2, i)) + (m3[c3[i]] or g1(k3, i)) + (m4[c4[i]] or g1(k4, i)) + (m5[c5[i]] or g1(k5, i))
        elif L == 4:
            while front:
                i, bit = bl[front.bit_length()]; front ^= bit
                layer |= (m0[c0[i]] or g0(k0, i)) + (m1[c1[i]] or g1(k1, i)) + (m2[c2[i]] or g1(k2, i)) + (m3[c3[i]] or g1(k3, i))
        elif L > 6:
            while front:
                i, bit = bl[front.bit_length()]; front ^= bit
                s = (m0[c0[i]] or g0(k0, i)) + (m1[c1[i]] or g1(k1, i)) + (m2[c2[i]] or g1(k2, i)) + (m3[c3[i]] or g1(k3, i)) + (m4[c4[i]] or g1(k4, i)) + (m5[c5[i]] or g1(k5, i)) + (m6[c6[i]] or g1(k6, i))
                if L > 7:
                    s += m7[c7[i]] or g1(k7, i)
                    if L > 8:
                        s += m8[c8[i]] or g1(k8, i)
                        if L > 9:
                            s += m9[c9[i]] or g1(k9, i)
                            s &= s << 1
                layer |= s
        else:
            while front:
                i, bit = bl[front.bit_length()]; front ^= bit
                s = (m0[c0[i]] or g0(k0, i)) + (m1[c1[i]] or g1(k1, i))
                if L > 2:
                    s += m2[c2[i]] or g1(k2, i)
                layer |= s
        if layer & back:
            return steps
        front = layer & unseen
        unseen ^= front
    return -1


def solve(data):
    mv = memoryview(data)
    answers = []
    recent = {}
    pos = 0
    end_data = len(data)
    while pos < end_data:
        eol = data.index(b"\n", pos)
        count = int(data[pos:eol])
        pos = eol + 1
        for _ in range(count):
            eol = data.index(b"\n", pos)
            header = data[pos:eol]
            start, end, size = header.split()
            n = int(size)
            stride = len(start) + 1
            pos = eol + 1
            stop = pos + n * stride
            cached = recent.get(header)
            if cached and data.startswith(data[pos:stop], cached[0]):
                result = cached[1]
            else:
                result = str(_distance(start, end, data, mv, pos, stop, n, stride))
                recent[header] = pos, result
            answers.append(result)
            pos = stop
    return "\n".join(answers) + "\n"


def main():
    env = posix.environ
    inputs = env.get(b"MAKEFUN_INPUT_DIR", b"/input")
    outputs = env.get(b"MAKEFUN_OUTPUT_DIR", b"/output")
    name, = posix.listdir(inputs)
    with open(inputs + b"/" + name, "rb") as source:
        result = solve(source.read())
    with open(outputs + b"/" + name[:-3] + b".out", "wb") as target:
        target.write(result.encode("ascii"))


if __name__ == "__main__":
    main()
