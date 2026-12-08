"""Generate bounded whole-word pools shared by the API and experiment."""

from .data import WORD


def recent_words(left):
    found = {}
    for match in WORD.finditer(left):
        word = match.group()
        if len(word) <= 64:
            found.pop(word.lower(), None)
            found[word.lower()] = word
    return list(reversed(found.values()))[:48]


def candidates(base, left, prefix, recent, cap=12, reserve=3):
    prefix = prefix.lower().replace("’", "'")
    ranked = base.ranked_scores(left, prefix, cap)
    local = []
    if reserve:
        for word in recent:
            if (
                word.lower().startswith(prefix)
                and word.lower() != prefix
                and word.lower() not in {w.lower() for w in local}
            ):
                local.append(word)
                if len(local) == reserve:
                    break
    local_keys = {w.lower() for w in local}
    rest = [w for w, _ in ranked if w not in local_keys]
    # One prominent local completion for typed prefixes; keep context leader for next words.
    keep = 0 if prefix and local else 1
    pool = (rest[:keep] + local + rest[keep:])[:cap]
    uncertain = len(ranked) > 1 and ranked[1][1] >= 0.65 * ranked[0][1]
    return pool, uncertain


def choose(pool, reranker, left):
    if not pool or reranker is None:
        return pool[:3]
    scores = reranker.score(left[-512:], pool)
    return [
        w
        for _, w in sorted(zip(scores, pool), key=lambda pair: (-pair[0], pair[1]))[:3]
    ]
