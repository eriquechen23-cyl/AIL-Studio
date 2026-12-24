"""Arrange overview cards and route arrows through the gutters between columns."""
from collections import Counter


def arrange(keys, edges, width, height):
    predecessors = {key: set() for key in keys}
    for source, target in edges:
        predecessors[target].add(source)

    # Folder aggregation may produce cycles even when the underlying workflow is acyclic.
    columns = {}
    pending = dict.fromkeys(keys)
    while pending:
        def unresolved(key):
            return len(predecessors[key].difference(columns))
        key = min(pending, key=unresolved)
        columns[key] = 1 + max((columns[p] for p in predecessors[key] if p in columns), default=-1)
        del pending[key]

    rows = Counter()
    gutters = Counter()
    routes = []
    for source, target in edges:
        a, b = columns[source], columns[target]
        source_side, target_side = (1, -1) if a < b else (-1, 1) if a > b else (1, 1)
        first = a + (source_side == 1)
        last = b + (target_side == 1)
        gutters[first] += 1
        if last != first:
            gutters[last] += 1
        routes.append(((source, source_side), (target, target_side),
                       first, last, gutters[first], gutters[last]))

    x = {}
    cursor = 0
    for col in range(max(columns.values(), default=-1) + 2):
        cursor += 48 + 13 * gutters[col]
        x[col] = cursor
        cursor += width
    positions = {}
    for key, col in columns.items():
        positions[key] = (x[col], rows[col] * (height + 54))
        rows[col] += 1

    def port(key_side, gutter, index):
        key, side = key_side
        left, top = positions[key]
        return left + (width if side == 1 else 0), top + height * index / (gutters[gutter] + 1)

    lines = []
    upper = -10
    for source, target, first, last, i, j in routes:
        sx, sy = port(source, first, i)
        tx, ty = port(target, last, j)
        u, v = x[first] - 18 - 13 * i, x[last] - 18 - 13 * j
        if first == last:
            lines.append([(sx, sy), (u, sy), (u, ty), (tx, ty)])
        else:
            upper -= 18
            lines.append([(sx, sy), (u, sy), (u, upper), (v, upper), (v, ty), (tx, ty)])
    return positions, lines
