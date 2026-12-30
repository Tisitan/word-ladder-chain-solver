"""Exact word ladder distances for the make.fun per-file runner."""

import os


# Each translation produces ASCII binary digits, one per dictionary row.
ALPHABET = ord('z') + 1
TABLES = [None] * ord('a') + [
    b'0' * c + b'1' + b'0' * (255 - c) for c in range(ord('a'), ALPHABET)
]
# BITS[-1] is the low bit. Include space for the extra START row.
BITS = [1 << i for i in range(500, -1, -1)]


def distance(start, end, block, n, stride):
    if start == end:
        return 0
    # The LF anchors the match to a complete fixed-width row.
    offset = block.find(end + b'\n')
    if offset < 0:
        return -1
    if stride == 2:
        return 1
    # A duplicate START has identical neighbors and cannot shorten a path.
    block = bytearray(block)
    block += start
    columns = []
    initial = []
    for j, letter in enumerate(end):
        col = block[j::stride]
        mask = int(col.translate(TABLES[letter]), 2)
        # Equal END masks force two positions to change together. If START
        # lies outside those rows, no sequence of single edits can enter.
        if mask in initial and not mask & 1:
            return -1
        initial.append(mask)
        cache = [None] * ALPHABET
        cache[letter] = mask
        columns.append((col, cache))

    first, left = columns.pop()
    second, right = columns.pop()
    if columns:
        last, tail = columns.pop()
    else:
        # A constant extra position leaves two-letter distances unchanged.
        last, tail = bytes(n + 1), [(2 << n) - 1]

    front = 1 << (n - offset // stride)
    back = 1
    back_size = 1
    unseen = ((2 << n) - 1) ^ front ^ back
    steps = 0
    while front:
        # Both frontiers are complete BFS layers. Their depths sum to steps.
        width = front.bit_count()
        if width > back_size:
            front, back = back, front
            back_size = width
        steps += 1
        layer = 0
        while front:
            # Columns and the bit table both count rows from the right.
            i = -front.bit_length()

            # Build other letter masks only on first use.
            a = left[first[i]]
            if a is None:
                left[first[i]] = a = int(first.translate(TABLES[first[i]]), 2)
            b = right[second[i]]
            if b is None:
                right[second[i]] = b = int(second.translate(TABLES[second[i]]), 2)
            # After two letters, matching either one is sufficient.
            same = a & b
            near = a | b
            for col, masks in columns:
                mask = masks[col[i]]
                if mask is None:
                    masks[col[i]] = mask = int(col.translate(TABLES[col[i]]), 2)
                # A mismatch here requires an exact match up to this point.
                near = same | (near & mask)
                same &= mask
            # Only the near mask is needed after the last column.
            mask = tail[last[i]]
            if mask is None:
                tail[last[i]] = mask = int(last.translate(TABLES[last[i]]), 2)
            near = same | (near & mask)
            if near & back:
                return steps
            layer |= near
            front ^= BITS[i]
        front = layer & unseen
        unseen ^= front
    return -1


def solve(data):
    answers = []
    recent = {}
    pos = 0
    # Each batch has its own count. Skip entire dictionaries by byte offset.
    while pos < len(data):
        eol = data.index(b'\n', pos)
        count = int(data[pos:eol])
        pos = eol + 1
        for _ in range(count):
            eol = data.index(b'\n', pos)
            header = data[pos:eol]
            start, end, size = header.split()
            n = int(size)
            stride = len(start) + 1
            pos = eol + 1
            stop = pos + n * stride
            # Identical headers can precede different dictionaries.
            cached = recent.get(header)
            if cached and data.startswith(data[pos:stop], cached[0]):
                result = cached[1]
            else:
                result = str(distance(start, end, data[pos:stop], n, stride))
                recent[header] = pos, result
            answers.append(result)
            pos = stop
    return '\n'.join(answers) + '\n'


def main():
    inputs = os.getenv('MAKEFUN_INPUT_DIR', '/input')
    outputs = os.getenv('MAKEFUN_OUTPUT_DIR', '/output')
    name, = os.listdir(inputs)
    with open(os.path.join(inputs, name), 'rb') as source:
        result = solve(source.read())
    with open(os.path.join(outputs, name[:-3] + '.out'), 'w', encoding='utf-8') as target:
        target.write(result)


if __name__ == '__main__':
    main()
