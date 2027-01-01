"""Rewrite Redone's pickup tiles in the stock Genesis graphics stream."""

from collections import defaultdict
from functools import lru_cache

from heart_pickup_resource import decode_genesis


def rewrite_pickup(resource, new_art):
    """Replace the pickup while retaining the resource's encoded length.

    Rewritten spans keep the original counts of flag groups, literals and
    references. Every decoded byte outside the pickup must stay identical.
    """
    decoded, groups, tokens = decode_genesis(resource)
    target = new_art + decoded[len(new_art):]
    size = len(target)
    prior = defaultdict(list)
    options = []
    by_start = {token.start: token for token in tokens}

    def same_reference(position, length, source):
        for index in range(length):
            address = (source + index) & 4095
            previous = position + index - 1 - ((position + index - 1 - address) & 4095)
            byte = target[previous] if previous >= 0 else 0
            if byte != target[position + index]:
                return False
        return True

    for position in range(size):
        available = {}
        key = target[position:position + 3]
        if len(key) == 3:
            earlier = prior[key]
            for source in reversed(earlier):
                length = 3
                while (length < 18 and position + length < size
                       and target[source + length] == target[position + length]):
                    length += 1
                for span in range(3, length + 1):
                    available.setdefault(span, source)
                if length == 18:
                    break
            if key == b'\0\0\0':
                for length in range(3, min(18, size - position) + 1):
                    if target[position + length - 1]:
                        break
                    available.setdefault(length, 4078)
            earlier.append(position)
        old = by_start.get(position)
        if old and old.source is not None and same_reference(position, old.end - position, old.source):
            available[old.end - position] = old.source
        options.append(available)

    def encode(sequence):
        result = bytearray()
        for offset in range(0, len(sequence), 8):
            group = sequence[offset:offset + 8]
            result.append(sum(1 << index for index, (length, _, _) in enumerate(group) if length == 1))
            for length, position, source in group:
                if length == 1:
                    result.append(target[position])
                else:
                    result.extend((source & 255, ((length - 3) << 4) | (source >> 8)))
        return bytes(result)

    def solve(first, last):
        start, encoded_start = groups[first]
        end, encoded_end = groups[last]
        original_tokens = tokens[first * 8:last * 8]
        if len(original_tokens) != (last - first) * 8:
            return None
        reference_count = encoded_end - encoded_start - (last - first) - len(original_tokens)
        literal_count = len(original_tokens) - reference_count

        @lru_cache(None)
        def fit(position, literals, references):
            if not literals and not references:
                return () if position == end else None
            if not literals + 3 * references <= end - position <= literals + 18 * references:
                return None
            old = by_start.get(position)
            old_length = old.end - position if old else 1
            spans = [1] if literals else []
            if references:
                spans.extend(options[position])
            spans.sort(key=lambda length: (abs(old_length - length), length))
            for length in spans:
                if position + length > end:
                    continue
                tail = fit(position + length, literals - (length == 1), references - (length != 1))
                if tail is not None:
                    return ((length, position, options[position].get(length)),) + tail
            return None

        sequence = fit(start, literal_count, reference_count)
        if sequence is None:
            return None
        result = encode(sequence)
        if len(result) != encoded_end - encoded_start:
            raise ValueError("Rewritten group length differs")
        return result

    patched = bytearray(resource)
    first = 0
    while first < len(groups) - 1:
        start, encoded_start = groups[first]
        _, encoded_end = groups[first + 1]
        original_group = tokens[first * 8:(first + 1) * 8]
        sequence = []
        for token in original_group:
            length = token.end - token.start
            if token.source is None:
                sequence.append((1, token.start, None))
            elif length in options[token.start]:
                sequence.append((length, token.start, options[token.start][length]))
            else:
                break
        if len(sequence) == len(original_group):
            data = encode(sequence)
            if len(data) != encoded_end - encoded_start:
                raise ValueError("Original group length differs")
            patched[encoded_start:encoded_end] = data
            first += 1
            continue
        for last in range(first + 1, min(len(groups) - 1, first + 46)):
            data = solve(first, last)
            if data is not None:
                patched[encoded_start:groups[last][1]] = data
                first = last
                break
        else:
            raise ValueError(f"No fixed-length rewrite for decoded offset {start}")

    result, _, _ = decode_genesis(patched)
    if result != target or len(patched) != len(resource):
        raise ValueError("Pickup rewrite changed the shared decoded art")
    return bytes(patched)
