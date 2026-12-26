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
    elements left at each level; masks too large to finish within
    the remaining levels are dropped while trimming the beam).
3.  If the bounds do not meet, a depth-first decision search asks
    whether a cover with one subset fewer than the upper bound exists,
    then one fewer still, and so on.  It branches on the rarest
    uncovered element, prunes with the size and packing bounds, and
    memoises uncovered masks already shown to need more subsets.
    Child masks are checked against the size bound and the memo in
    the parent, so hopeless branches cost no recursive call, and
    per-element tables are keyed by the element's single bit so the
    hot loops need no bit_length() to find their branch element.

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
    # The same tables keyed by an element's single bit: the lowest set
    # bit of a mask is then itself the lookup key.
    no_conflict_by_bit = {1 << element: no_conflict[element]
                          for element in range(universe_size)}
    branches_by_bit = {1 << element: branches[element]
                       for element in range(universe_size)}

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
            # Trim to the BEAM_WIDTH masks with the fewest elements
            # left.  Counts lie in 0..universe_size, so bucketing by
            # count replaces a sort; buckets are filled in set order,
            # which keeps the same masks a stable sort would.  A mask
            # larger than the biggest subsets that could still be
            # taken (upper - 1 - level of them) can never finish in
            # time to improve the upper bound, so it is dropped here
            # instead of taking a beam slot.
            cap = size_prefix[upper - 1 - level]
            buckets = [[] for _ in range(universe_size + 1)]
            for state in next_states:
                count = state.bit_count()
                if count <= cap:
                    buckets[count].append(state)
            trimmed = []
            for bucket in buckets:
                trimmed.extend(bucket)
                if len(trimmed) >= BEAM_WIDTH:
                    break
            next_states = set(trimmed[:BEAM_WIDTH])
        states = next_states
    if upper == lower:
        return upper

    # Exact decision search: can the uncovered mask be covered with
    # k subsets?  Memoised failures record the largest k already
    # shown impossible for a mask.
    failed = {}

    def can_cover(uncovered, k, count):
        # count is uncovered.bit_count(), computed by the caller so
        # the size bound can prune a child before recursing into it.
        if not uncovered:
            return True
        if k == 0 or count > size_prefix[k]:
            return False
        if failed.get(uncovered, -1) >= k:
            return False
        remaining = uncovered
        packing = 0
        while remaining:
            packing += 1
            if packing > k:
                return False
            remaining &= no_conflict_by_bit[remaining & -remaining]
        branch_list = branches_by_bit[uncovered & -uncovered]
        if k == 1:
            for negated in branch_list:
                if uncovered & negated == 0:
                    return True
            return False
        child_k = k - 1
        child_cap = size_prefix[child_k]
        for negated in branch_list:
            child = uncovered & negated
            child_count = child.bit_count()
            if child_count > child_cap:
                continue
            if child and failed.get(child, -1) >= child_k:
                continue
            if can_cover(child, child_k, child_count):
                return True
        if k > failed.get(uncovered, -1):
            failed[uncovered] = k
        return False

    answer = upper
    for k in range(upper - 1, lower - 1, -1):
        if can_cover(full, k, universe_size):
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
