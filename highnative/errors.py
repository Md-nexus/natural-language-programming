"""Plain-language messages (rulebook rules 41 to 45)."""


class Problem(Exception):
    def __init__(self, message, path=None, line=None, column=None, length=1, hint=None):
        super().__init__(message)
        self.message = message
        self.path = path
        self.line = line
        self.column = column
        self.length = length
        self.hint = hint

    def report(self, sources):
        where = f"Line {self.line}: " if self.line else ""
        if self.path and len(sources) > 1:
            where = f"{self.path.name}, line {self.line}: " if self.line else f"{self.path.name}: "
        out = [where + self.message]
        lines = sources.get(self.path, "").split("\n")
        if self.line and 0 < self.line <= len(lines):
            text = lines[self.line - 1].replace("\t", " ")
            out += ["", "    " + text]
            if self.column:
                out.append("    " + " " * (self.column - 1) + "^" * max(1, self.length))
        if self.hint:
            out += ["", self.hint]
        return "\n".join(out)


def distance(a, b):
    """Letters added, removed, changed or swapped."""
    rows = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        rows[i][0] = i
    for j in range(len(b) + 1):
        rows[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = a[i - 1] != b[j - 1]
            rows[i][j] = min(rows[i - 1][j] + 1, rows[i][j - 1] + 1, rows[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                rows[i][j] = min(rows[i][j], rows[i - 2][j - 2] + 1)
    return rows[-1][-1]


def did_you_mean(word, known):
    allowed = 1 if len(word) <= 4 else 2
    scored = sorted((distance(word, k), k) for k in set(known) if k != word)
    best = [k for d, k in scored if d <= allowed and d == scored[0][0]]
    if not best:
        return None
    return "Did you mean " + " or ".join(f'"{k}"' for k in best) + "?"
