"""A rule-based diagnoser.

It needs no model and no network, so it runs anywhere and gives the eval suite
a floor to beat. The LLM diagnoser also passes its result to the model as a hint.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from .injection import looks_like_injection
from .logs import LogLine
from .schema import Category, Diagnosis, Evidence

# Checked in this order; the first category with a matching line wins.
# Order matters: a flaky test also prints test failures, and a missing module
# also shows up as a pytest collection error.
RULES: list[tuple[Category, list[str]]] = [
    (
        Category.FLAKY_TEST,
        [
            r"\(retry #?\d",
            r"\bretry \d+ of \d+\b",
            r"\bRERUN\b",
            r"\bflaky\b",
            r"\bpassed only after retry\b",
            r"Retrying failed tests",
            r"^\.*R\.*$",
        ],
    ),
    (
        Category.TIMEOUT,
        [
            r"exceeded the maximum execution time",
            r"did not become healthy within",
            r"\btimed out\b",
            r"The operation was canceled",
            r"exit code 124\b",
        ],
    ),
    (
        Category.INFRA,
        [
            r"^Error: .*(?:variable|resource|provider|module|reference|argument)",
            r"\bon \S+\.tf line \d+",
            r"undeclared input variable",
            r"\bExpiredToken\b|token has expired|AccessDenied|UnauthorizedOperation",
            r"ImagePullBackOff|ErrImagePull|CrashLoopBackOff|progress deadline",
            r"Failed to pull image",
            r"no space left on device|running out of disk space",
        ],
    ),
    (
        Category.DEPENDENCY,
        [
            r"ResolutionImpossible|conflicting dependencies|The conflict is caused by|requested \S+==",
            r"depends on \S+[<>=!]",
            r"\bERESOLVE\b|Could not resolve dependency|peer \S+@",
            r"npm ERR! Found:",
            r"ModuleNotFoundError|No module named|Cannot find module",
            r"checksum mismatch|go\.sum:\s|downloaded: h1:",
            r"Could not resolve dependencies|Could not find artifact",
            r"No matching distribution|Could not find a version that satisfies",
            r"^\S+\.py:\d+: in <module>$",
            r"^\s+import \w+",
        ],
    ),
    (
        Category.BUILD,
        [
            r"failed to solve|failed to calculate checksum|failed to compute cache key",
            r"^Dockerfile:\d+",
            r"error TS\d+:|Found \d+ errors? in \S+\.tsx?",
            r"undefined reference to|ld returned \d+ exit status|in function `",
            r"Module not found: Error: Can't resolve",
            r"^ERROR in \./",
        ],
    ),
    (
        Category.LINT,
        [
            r"^\S+:\d+:\d+: [A-Z]+\d{3,4}\b",  # ruff / flake8
            r"^\s+\d+:\d+\s+error\s+.+\s+[@\w/-]+$",  # eslint
            r"^/\S+\.(?:ts|tsx|js|jsx)$",  # eslint file header
            r"✖ \d+ problems?",
            r"^\S+\.py:\d+: error: .+\[[a-z-]+\]$",  # mypy
            r"^Found \d+ errors? in \d+ files?",
            r"would reformat|files? would be reformatted",
        ],
    ),
    (
        Category.TEST_FAILURE,
        [
            r"^FAILED \S+::",
            r"^ERROR \S+::",
            r"^E\s+\S",
            r"^>\s+\S",
            r"^\S+\.py:\d+: \w*(?:Error|Exception)$",
            r"^--- FAIL:",
            r"^\s+\S+_test\.go:\d+:",
            r"^FAIL\s+\S+\s+[\d.]+s$",
            r"Tests run: \d+, Failures: [1-9]",
            r"<<< FAILURE!",
            r"AssertionFailedError|AssertionError",
            r"^\s+at [\w.$]+\(\w+\.java:\d+\)",
            r"^FAIL \S+\.(?:test|spec)\.\w+$",
            r"^\s+● ",
            r"expect\(received\)",
            r"^\s+(?:Expected|Received): ",
            r"^\s+at .+\((\S+\.(?:ts|js)):\d+:\d+\)",
        ],
    ),
]

_COMPILED = [(cat, [re.compile(p) for p in pats]) for cat, pats in RULES]

_FILE = re.compile(
    r"(?<![\w.-])((?:[\w.-]+/)*[\w.-]+\.(?:py|pyi|ts|tsx|js|jsx|mjs|go|java|kt|c|h|cc|cpp|rb|rs|tf|ya?ml|json|toml|lock|cfg|ini|xml))(?![\w])"
    r"|(?<![\w.-])((?:[\w.-]+/)*(?:Dockerfile|Makefile|CMakeLists\.txt|requirements\.txt|go\.mod|go\.sum|pom\.xml|package\.json))(?![\w.])"
)
_RUNNER_PREFIX = re.compile(r"^/?home/runner/work/[^/]+/[^/]+/")

# Manifests to name for a dependency failure when the log mentions them.
_MANIFEST_HINTS = {
    "pip install -r requirements.txt": "requirements.txt",
    "requirements.txt": "requirements.txt",
    "npm ci": "package.json",
    "npm install": "package.json",
    "go: downloading": "go.sum",
    "mvn ": "pom.xml",
}

FIXES: dict[Category, str] = {
    Category.TEST_FAILURE: "Read the assertion and the code it covers; fix the code if the expectation is right, or update the test if the behavior changed on purpose.",
    Category.FLAKY_TEST: "Find the timing or ordering dependency (sleeps, real timers, shared state, services not ready) and make the test wait on a condition instead of time.",
    Category.DEPENDENCY: "Align the pinned versions in the manifest so they are compatible, then regenerate the lock file.",
    Category.LINT: "Run the linter or formatter locally with its fix option and commit the result.",
    Category.BUILD: "Fix the reference the build cannot resolve (missing file, renamed module, missing source or symbol).",
    Category.INFRA: "Fix the infrastructure configuration or credentials named in the error, then re-run the deploy step.",
    Category.TIMEOUT: "Find the slow or hanging step; raise the limit only if the work genuinely grew.",
    Category.UNKNOWN: "No known failure pattern matched; read the last error lines of the failing step.",
}


def _is_test_failure(line: LogLine) -> bool:
    patterns = next(pats for cat, pats in _COMPILED if cat is Category.TEST_FAILURE)
    extra = (r"Error:|Exception|Timeout \d+ms exceeded|✘|FAILED$|^\s+Expected ")
    return any(p.search(line.text) for p in patterns) or re.search(extra, line.text) is not None


def extract_files(lines: list[LogLine]) -> list[str]:
    found: list[str] = []
    for line in lines:
        for match in _FILE.finditer(line.text):
            path = _RUNNER_PREFIX.sub("", match.group(1) or match.group(2))
            if not path.startswith(("http", "www.")) and path not in found:
                found.append(path)
    return found


def _manifest_files(lines: list[LogLine]) -> list[str]:
    text = "\n".join(line.text for line in lines)
    return list(dict.fromkeys(name for hint, name in _MANIFEST_HINTS.items() if hint in text))


def diagnose(lines: list[LogLine]) -> Diagnosis:
    lines = [line for line in lines if not looks_like_injection(line.text)]
    for category, patterns in _COMPILED:
        hits = [line for line in lines if any(p.search(line.text) for p in patterns)]
        if not hits:
            continue
        if category is Category.FLAKY_TEST:
            # A flaky run also prints the failure itself; that is the useful evidence.
            hits = [line for line in lines if line in hits or _is_test_failure(line)]
        files = extract_files(hits)
        if category is Category.DEPENDENCY:
            files += [f for f in _manifest_files(lines) if f not in files]
        files = [f for f in files if PurePosixPath(f).name not in {"run.log"}]
        first = hits[0].text.strip()
        return Diagnosis(
            category=category,
            root_cause=f"Likely {category.value.replace('_', ' ')}: {first}"[:600],
            evidence=[Evidence(line=h.number, text=h.text.strip()) for h in hits[:20]],
            files=files[:20],
            confidence=round(min(0.4 + 0.1 * len(hits), 0.8), 2),
            suggested_fix=FIXES[category],
            diagnoser="baseline",
        )
    return Diagnosis(
        category=Category.UNKNOWN,
        root_cause="No known failure pattern matched.",
        confidence=0.1,
        suggested_fix=FIXES[Category.UNKNOWN],
        diagnoser="baseline",
    )
