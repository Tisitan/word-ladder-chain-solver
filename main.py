"""Exact word ladder distances for the make.fun per-file runner."""

import os


# Each translation produces ASCII binary digits, one per dictionary row.
ALPHABET = ord('z') + 1
TABLES = [b'0' * c + b'1' + b'0' * (255 - c) for c in range(ALPHABET)]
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
    block += start
    first = block[::stride]
    second = block[1::stride]
    left = [None] * ALPHABET
    right = [None] * ALPHABET
    columns = [(block[j::stride], [None] * ALPHABET) for j in range(2, stride - 1)]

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

            # Materialize only the letter masks the search actually uses.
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
            if near & back:
                return steps
            layer |= near
            front ^= BITS[i]
        front = layer & unseen
        unseen ^= front
    return -1


def solve(data):
    answers = []
    pos = 0
    # Each batch has its own count. Skip entire dictionaries by byte offset.
    while pos < len(data):
        eol = data.index(b'\n', pos)
        count = int(data[pos:eol])
        pos = eol + 1
        for _ in range(count):
            eol = data.index(b'\n', pos)
            start, end, size = data[pos:eol].split()
            n = int(size)
            stride = len(start) + 1
            pos = eol + 1
            stop = pos + n * stride
            answers.append(str(distance(start, end, data[pos:stop], n, stride)))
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
