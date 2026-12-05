"""Static checks for code blocks in a student's message.

This is an "agent tool": the findings are given to the model as extra
evidence, and shown to the student. It is deliberately lightweight (no
execution of user code, ever) and covers Python plus the languages common in
computer engineering coursework: C/C++, Java, JavaScript and Verilog.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field

FENCE_RE = re.compile(r"```([\w+#.-]*)[^\n]*\n(.*?)```", re.DOTALL)
MAX_BLOCKS = 5
MAX_CHARS = 50_000

_ALIASES = {
    "py": "python", "python3": "python", "c++": "cpp", "cc": "cpp", "h": "c", "hpp": "cpp",
    "js": "javascript", "ts": "typescript", "v": "verilog", "sv": "verilog",
    "systemverilog": "verilog", "cs": "csharp", "c#": "csharp",
}
_C_LIKE = {"c", "cpp", "java", "javascript", "typescript", "csharp", "verilog", "go", "rust"}
_MUTABLE_DEFAULTS = (ast.List, ast.Dict, ast.Set)
_PAIRS = {")": "(", "]": "[", "}": "{"}


@dataclass
class Finding:
    severity: str  # "error" | "warning" | "info"
    message: str
    line: int | None = None

    def render(self) -> str:
        where = f"line {self.line}: " if self.line else ""
        return f"{self.severity.upper()} {where}{self.message}"


@dataclass
class BlockResult:
    language: str
    findings: list[Finding] = field(default_factory=list)


@dataclass
class AnalysisReport:
    blocks: list[BlockResult]

    def to_markdown(self) -> str:
        out = []
        for i, block in enumerate(self.blocks, start=1):
            out.append(f"**Block {i} ({block.language})**")
            if block.findings:
                out.extend(f"- {f.render()}" for f in block.findings)
            else:
                out.append("- No issues found by the static checks (this does not prove the code is correct).")
        return "\n".join(out)

    def to_prompt(self) -> str:
        return (
            "Static analysis tool results for the student's code (automated, may contain false "
            "positives; verify before relying on them, and never claim the code was executed):\n"
            + self.to_markdown()
        )


def _normalize_language(tag: str, code: str) -> str:
    tag = tag.lower().strip()
    if tag:
        return _ALIASES.get(tag, tag)
    if re.search(r"\bendmodule\b", code):
        return "verilog"
    if re.search(r"^\s*#include\b", code, re.M):
        return "c"
    if re.search(r"^\s*(def |import |from \w+ import |class \w+.*:)", code, re.M):
        return "python"
    return "unknown"


def _strip_c_style(code: str) -> str:
    """Blank out comments and string/char literals, keeping line numbers intact."""
    out, i, n = [], 0, len(code)
    while i < n:
        two = code[i : i + 2]
        ch = code[i]
        if two == "//":
            while i < n and code[i] != "\n":
                out.append(" ")
                i += 1
        elif two == "/*":
            end = code.find("*/", i + 2)
            end = n if end == -1 else end + 2
            out.extend("\n" if c == "\n" else " " for c in code[i:end])
            i = end
        elif ch in "\"'":
            quote = ch
            out.append(" ")
            i += 1
            while i < n and code[i] != quote and code[i] != "\n":
                if code[i] == "\\" and i + 1 < n:
                    out.append(" ")
                    i += 1
                out.append(" ")
                i += 1
            if i < n and code[i] == quote:
                out.append(" ")
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _check_brackets(clean: str) -> list[Finding]:
    findings, stack = [], []
    for lineno, line in enumerate(clean.splitlines(), start=1):
        for ch in line:
            if ch in "([{":
                stack.append((ch, lineno))
            elif ch in _PAIRS:
                if not stack:
                    findings.append(Finding("error", f"Unmatched closing '{ch}'.", lineno))
                elif stack[-1][0] != _PAIRS[ch]:
                    findings.append(Finding("error", f"Mismatched '{ch}' (expected a closer for '{stack[-1][0]}' opened on line {stack[-1][1]}).", lineno))
                    stack.pop()
                else:
                    stack.pop()
    for ch, lineno in stack:
        findings.append(Finding("error", f"'{ch}' is never closed.", lineno))
    return findings


def _analyze_python(code: str) -> list[Finding]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [Finding("error", f"Syntax error: {exc.msg}.", exc.lineno)]
    except (ValueError, RecursionError) as exc:
        return [Finding("warning", f"Could not parse this block ({type(exc).__name__}).")]
    findings: list[Finding] = []
    imported: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported[(alias.asname or alias.name).split(".")[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    findings.append(Finding("warning", "Wildcard import hides where names come from.", node.lineno))
                elif node.module != "__future__":
                    imported[alias.asname or alias.name] = node.lineno
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(Finding("warning", "Bare 'except:' also catches KeyboardInterrupt; catch specific exceptions.", node.lineno))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(isinstance(d, _MUTABLE_DEFAULTS) for d in node.args.defaults + node.args.kw_defaults if d):
                findings.append(Finding("warning", f"Mutable default argument in '{node.name}()' is shared between calls.", node.lineno))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            findings.append(Finding("warning", f"'{node.func.id}()' on untrusted input is a security risk.", node.lineno))
        elif isinstance(node, ast.Compare):
            for op, right in zip(node.ops, node.comparators):
                if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant) and right.value is None:
                    findings.append(Finding("info", "Compare to None with 'is' / 'is not'.", node.lineno))
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    for name, lineno in imported.items():
        if name not in used:
            findings.append(Finding("warning", f"'{name}' is imported but never used.", lineno))
    return sorted(findings, key=lambda f: f.line or 0)


def _count(clean: str, pattern: str) -> int:
    return len(re.findall(pattern, clean))


def _analyze_verilog(clean: str) -> list[Finding]:
    findings = []
    pairs = [
        (r"\bmodule\b", r"\bendmodule\b", "module/endmodule"),
        (r"\bbegin\b", r"\bend\b", "begin/end"),
        (r"\b(?:case|casex|casez)\b", r"\bendcase\b", "case/endcase"),
        (r"\bfunction\b", r"\bendfunction\b", "function/endfunction"),
        (r"\btask\b", r"\bendtask\b", "task/endtask"),
    ]
    for open_re, close_re, label in pairs:
        opened, closed = _count(clean, open_re), _count(clean, close_re)
        if opened != closed:
            findings.append(Finding("error", f"Unbalanced {label}: {opened} opening vs {closed} closing."))
    return findings


def _analyze_c_family(clean: str, lang: str) -> list[Finding]:
    findings = _check_brackets(clean)
    for lineno, line in enumerate(clean.splitlines(), start=1):
        if lang in {"c", "cpp"}:
            if re.search(r"\bgets\s*\(", line):
                findings.append(Finding("error", "gets() is unsafe (no bounds checking); use fgets().", lineno))
            if re.search(r"\bstrcpy\s*\(", line):
                findings.append(Finding("warning", "strcpy() can overflow the buffer; prefer strncpy()/snprintf().", lineno))
            if re.search(r'\bscanf\s*\(\s*"[^"]*%s', line) or re.search(r"\bscanf\s*\(\s*%s", line):
                findings.append(Finding("warning", "scanf with %s has no length limit.", lineno))
        if lang != "verilog" and re.search(r"\b(?:if|while)\s*\(\s*[A-Za-z_]\w*\s*=\s*[^=]", line):
            findings.append(Finding("warning", "Assignment '=' inside a condition; did you mean '=='?", lineno))
    if lang == "verilog":
        findings.extend(_analyze_verilog(clean))
    return findings


def analyze_code(code: str, language: str) -> BlockResult | None:
    """Analyze one block; returns None for unsupported languages."""
    code = code[:MAX_CHARS]
    if language == "python":
        return BlockResult("python", _analyze_python(code))
    if language in _C_LIKE:
        clean = _strip_c_style(code)
        return BlockResult(language, _analyze_c_family(clean, language))
    return None


def analyze_message(text: str) -> AnalysisReport | None:
    """Analyze fenced code blocks found in ``text``."""
    results = []
    for match in FENCE_RE.finditer(text):
        if len(results) >= MAX_BLOCKS:
            break
        code = match.group(2)
        language = _normalize_language(match.group(1), code)
        result = analyze_code(code, language)
        if result:
            results.append(result)
    return AnalysisReport(results) if results else None
