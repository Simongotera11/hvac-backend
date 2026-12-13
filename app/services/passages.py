"""Rank overlapping excerpts across the documents returned by Azure Search."""
from app.services.private_pdfs import blob_name

import base64
import binascii
import math
import re
from collections import Counter
from urllib.parse import unquote, urlsplit

_WORD = re.compile(r"[^\W_]+")
_STOP_WORDS = set("a an and are as at be by can do does for from how in is it of on or "
                  "that the this to what which with".split())


def _terms(text):
    return [word for word in _WORD.findall(text.casefold()) if word not in _STOP_WORDS]


def manual_name(result):
    path = result.get("metadata_storage_name") or result.get("metadata_storage_path") or ""
    if not path:
        return None
    if "/" not in path and "." not in path:
        try:
            decoded = base64.urlsafe_b64decode(path + "===").decode()
            if decoded.startswith(("https://", "http://")):
                path = decoded
        except (ValueError, UnicodeError, binascii.Error):
            return None
    return unquote(urlsplit(path).path.rsplit("/", 1)[-1]) or None


def select_passages(results, question, search_query, limit):
    if limit <= 0:
        return []
    query = set(_terms(search_query))
    primary = _terms(question)
    primary_terms = set(primary)
    phrases = set(zip(primary, primary[1:]))
    frequency = Counter()
    candidates = []
    size = min(1200, limit)
    for rank, result in enumerate(results, 1):
        field = next((k for k in ("content", "merged_content", "text", "chunk")
                      if isinstance(result.get(k), str) and result[k].strip()), None)
        if not field:
            continue
        document = result[field]
        for start in range(0, len(document), max(1, size * 3 // 4)):
            excerpt = document[start:start + size]
            words = _terms(excerpt)
            counts = Counter(word for word in words if word in query)
            frequency.update(counts.keys())
            pairs = phrases.intersection(zip(words, words[1:]))
            candidates.append((rank, start, excerpt, field, counts, pairs))
            if start + size >= len(document):
                break

    # Rare terms (e.g. fault codes) and adjacent question terms carry more weight.
    idf = {word: math.log1p((len(candidates) - count + 0.5) / (count + 0.5))
           for word, count in frequency.items()}

    def relevance(candidate):
        counts, pairs = candidate[-2:]
        return (sum(idf[word] * (2 if word in primary_terms else 0.5) * (2 * n / (1 + n))
                    for word, n in counts.items())
                + sum(idf[a] + idf[b] for a, b in pairs))

    selected = []
    seen = set()
    remaining = limit
    for rank, start, excerpt, field, counts, _ in sorted(candidates, key=relevance, reverse=True):
        # Keep Azure's leading excerpt as a fallback for purely semantic matches.
        if selected and not counts:
            break
        if not excerpt.strip() or excerpt in seen:
            continue
        end = start + len(excerpt)
        overlaps = [p for p in selected if p["rank"] == rank
                    and p["offset"] < end and start < p["offset"] + len(p["content"])]
        if overlaps:
            # Join through the original page, preserving the highest-ranked citation.
            left = min(start, *(p["offset"] for p in overlaps))
            right = max(end, *(p["offset"] + len(p["content"]) for p in overlaps))
            reclaimed = sum(len(p["content"]) + 2 for p in overlaps)
            extra = right - left + 2 - reclaimed
            if extra <= remaining:
                overlaps[0].update(offset=left, content=results[rank - 1][field][left:right])
                for absorbed in overlaps[1:]:
                    selected.remove(absorbed)
                remaining -= extra
                seen.add(excerpt)
            continue
        # Keep passages intact rather than appending a fragment of the next one.
        required = len(excerpt) + (2 if selected else 0)
        if required > remaining:
            continue
        selected.append({"content": excerpt, "rank": rank, "offset": start, "field": field,
                         "manual": manual_name(results[rank - 1]),
                         "score": results[rank - 1].get("@search.score")})
        result = results[rank - 1]
        blob = blob_name(result.get("metadata_storage_path"))
        if blob:
            selected[-1]["blob"] = blob
            if isinstance(result.get("page"), int) and result["page"] > 0:
                selected[-1]["page"] = result["page"]
        seen.add(excerpt)
        remaining -= required
        if remaining <= 0:
            break
    for number, passage in enumerate(selected, 1):
        passage["id"] = number
    return selected
