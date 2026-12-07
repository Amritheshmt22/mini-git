"""Line diff between two texts, using the longest common subsequence."""


def diff_lines(a, b):
    """Return a list of (tag, line): tag is ' ' (same), '-' (removed) or '+' (added)."""
    n, m = len(a), len(b)
    table = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            table[i][j] = table[i + 1][j + 1] + 1 if a[i] == b[j] else max(table[i + 1][j], table[i][j + 1])
    out, i, j = [], 0, 0
    while i < n and j < m:
        if a[i] == b[j]:
            out.append((" ", a[i])); i += 1; j += 1
        elif table[i + 1][j] >= table[i][j + 1]:
            out.append(("-", a[i])); i += 1
        else:
            out.append(("+", b[j])); j += 1
    out += [("-", x) for x in a[i:]]
    out += [("+", x) for x in b[j:]]
    return out


def format_diff(old_text, new_text, name):
    changes = diff_lines(old_text.splitlines(), new_text.splitlines())
    if all(t == " " for t, _ in changes):
        return ""
    return f"--- a/{name}\n+++ b/{name}\n" + "\n".join(f"{t}{line}" for t, line in changes) + "\n"
