"""Limit optional polish to the sentences singled out by a reader."""

import re


def check_passages(article, feedback):
    """Read exact, uniquely locatable excerpts. Older free text has no scope."""
    passages = re.findall(r"(?m)^[ \t]*【稿中】([^\r\n]*)", feedback)
    result = []
    for part in passages:
        part = part.strip()
        if not part or article.count(part) != 1:
            raise ValueError("校对范围不清，请逐字摘出稿中能唯一定位的原句")
        result.append(part)
    return result


_SENTENCE = re.compile(r"[^\n\r]+?(?:[。！？]+[”’」』]*|(?=[\r\n]|$))")


def kept_neighbours(original, replacement, flags):
    """Match whole, ordered sentences. Only reviewed sentences may change.

    A flagged sentence can become zero, one or several sentences. Matching
    whole sentences matters: an unchanged suffix can hide a new negation.
    """
    targets = [match.span() for part in set(flags) if part and part in original
               for match in re.finditer(re.escape(part), original)]
    if not targets:
        return original == replacement
    # Each set of adjacent marked sentences is a gap between fixed runs.
    runs = [[]]
    for sentence in _SENTENCE.finditer(original):
        if any(start < sentence.end() and end > sentence.start() for start, end in targets):
            runs.append([])
        elif sentence.group().strip():
            runs[-1].append(sentence.group().strip())
    after = [m.group().strip() for m in _SENTENCE.finditer(replacement) if m.group().strip()]
    if len(runs) == 1:
        return after == runs[0]
    cursor, stop = len(runs[0]), len(after) - len(runs[-1])
    if cursor > stop or after[:cursor] != runs[0] or after[stop:] != runs[-1]:
        return False
    for run in runs[1:-1]:
        while cursor + len(run) <= stop and after[cursor:cursor + len(run)] != run:
            cursor += 1
        if cursor + len(run) > stop:
            return False
        cursor += len(run)
    return True
