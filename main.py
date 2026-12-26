"""Exact minimum set cover for a batch of small instances.

Each instance has at most 40 elements and 64 subsets, so a subset is a
Python int used as a bitmask.  The solver works in three stages:

1.  Preprocessing: elements are relabelled by increasing frequency (so
    the lowest set bit of an uncovered mask is a rarest uncovered
    element), duplicate and dominated subsets are dropped, and two
    cheap lower bounds are computed (largest-subset sizes and a greedy
    packing of elements no two of which share a subset).
2.  An upper bound from the greedy cover, improved by a beam search
    over uncovered masks (branching on the subsets that cover the
    rarest uncovered element, keeping the 64 masks with the fewest
    elements left at each level).
3.  If the bounds do not meet, a depth-first decision search asks
    whether a cover with one subset fewer than the upper bound exists,
    then one fewer still, and so on.  It branches on the rarest
    uncovered element, prunes with the size and packing bounds, and
    memoises uncovered masks already shown to need more subsets.

Input is read from the only .in file in $MAKEFUN_INPUT_DIR (default
/input) and the answer written to the same id in $MAKEFUN_OUTPUT_DIR
(default /output).  With no .in file there, it falls back to reading
standard input and writing standard output, for local testing.
"""

import os
import sys
from itertools import accumulate

BEAM_WIDTH = 64


def solve_instance(universe_size, subsets):
    """Minimum number of subsets covering the universe, or -1."""
    frequency = [0] * universe_size
    for elements in subsets:
        for element in elements:
            frequency[element] += 1
    if 0 in frequency:
        return -1

    # Relabel elements by increasing frequency: bit 0 is a rarest
    # element, so the lowest set bit of any mask is a good branch
    # element and a good first packing element.
    order = sorted(range(universe_size), key=frequency.__getitem__)
    bit = [0] * universe_size
    for rank, element in enumerate(order):
        bit[element] = 1 << rank
    masks = list({sum(map(bit.__getitem__, elements))
                  for elements in subsets if elements})
    full = (1 << universe_size) - 1
    if full in masks:
        return 1

    # Drop dominated subsets: a subset contained in another is never
    # needed.  A dominator of a mask must contain its lowest element,
    # so only the subsets through that element need checking.
    through = [[] for _ in range(universe_size)]
    for index, mask in enumerate(masks):
        rest = mask
        while rest:
            lowest = rest & -rest
            through[lowest.bit_length() - 1].append(index)
            rest ^= lowest
    kept = []
    for index, mask in enumerate(masks):
        dominated = False
        for other in through[(mask & -mask).bit_length() - 1]:
            if other != index and mask | masks[other] == masks[other]:
                dominated = True
                break
        if not dominated:
            kept.append(mask)
    masks = kept
    masks.sort()
    masks.sort(key=int.bit_count, reverse=True)
    sizes = [mask.bit_count() for mask in masks]

    # Lower bound: even the largest subsets together must reach the
    # whole universe.
    size_prefix = list(accumulate(sizes, initial=0))
    lower = 1
    while size_prefix[lower] < universe_size:
        lower += 1

    # For each element, the union of the subsets containing it (the
    # elements that conflict with it in a packing), and the negated
    # masks of the subsets through it (for branching: the still
    # uncovered mask after taking a subset is uncovered & ~subset).
    conflict = [0] * universe_size
    branches = [[] for _ in range(universe_size)]
    for mask in masks:
        negated = ~mask
        rest = mask
        while rest:
            lowest = rest & -rest
            element = lowest.bit_length() - 1
            conflict[element] |= mask
            branches[element].append(negated)
            rest ^= lowest
    no_conflict = [~union for union in conflict]

    # Lower bound: a greedy packing of uncovered elements, no two of
    # which lie in a common subset, needs one subset per element.
    remaining = full
    packing = 0
    while remaining:
        element = (remaining & -remaining).bit_length() - 1
        packing += 1
        remaining &= no_conflict[element]
    if packing > lower:
        lower = packing

    # Upper bound: the greedy cover.
    uncovered = full
    upper = 0
    while uncovered:
        gains = list(map(int.bit_count, map(uncovered.__and__, masks)))
        uncovered &= ~masks[gains.index(max(gains))]
        upper += 1
    if upper == lower:
        return upper

    # Upper bound improved by beam search over uncovered masks.
    states = {full}
    for level in range(1, upper):
        next_states = set()
        for state in states:
            element = (state & -state).bit_length() - 1
            for negated in branches[element]:
                next_states.add(state & negated)
        if 0 in next_states:
            upper = level
            break
        if len(next_states) > BEAM_WIDTH:
            next_states = set(
                sorted(next_states, key=int.bit_count)[:BEAM_WIDTH])
        states = next_states
    if upper == lower:
        return upper

    # Exact decision search: can the uncovered mask be covered with
    # k subsets?  Memoised failures record the largest k already
    # shown impossible for a mask.
    failed = {}

    def can_cover(uncovered, k):
        if not uncovered:
            return True
        if k == 0:
            return False
        if uncovered.bit_count() > size_prefix[k]:
            return False
        seen = failed.get(uncovered)
        if seen is not None and seen >= k:
            return False
        remaining = uncovered
        packing = 0
        while remaining:
            element = (remaining & -remaining).bit_length() - 1
            packing += 1
            if packing > k:
                return False
            remaining &= no_conflict[element]
        element = (uncovered & -uncovered).bit_length() - 1
        if k == 1:
            for negated in branches[element]:
                if uncovered & negated == 0:
                    return True
            return False
        for negated in branches[element]:
            if can_cover(uncovered & negated, k - 1):
                return True
        seen = failed.get(uncovered)
        if seen is None or k > seen:
            failed[uncovered] = k
        return False

    answer = upper
    for k in range(upper - 1, lower - 1, -1):
        if can_cover(full, k):
            answer = k
        else:
            break
    return answer


def solve(data):
    numbers = list(map(int, data.split()))
    position = 1
    answers = []
    for _ in range(numbers[0]):
        universe_size, subset_count = numbers[position], numbers[position + 1]
        position += 2
        subsets = []
        for _ in range(subset_count):
            size = numbers[position]
            position += 1
            subsets.append(numbers[position:position + size])
            position += size
        answers.append(str(solve_instance(universe_size, subsets)))
    return "\n".join(answers) + "\n"


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = []
    if os.path.isdir(input_dir):
        names = [name for name in os.listdir(input_dir)
                 if name.endswith(".in")]
    if names:
        name = sorted(names)[0]
        with open(os.path.join(input_dir, name), "rb") as handle:
            data = handle.read()
        os.makedirs(output_dir, exist_ok=True)
        output_name = name[:-3] + ".out"
        with open(os.path.join(output_dir, output_name), "w") as handle:
            handle.write(solve(data))
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
