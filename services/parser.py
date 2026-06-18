import os

ALLOWED_EXTENSIONS = [
    ".py", ".pyw",
    ".java",
    ".c", ".h",
    ".cpp", ".cc", ".cxx", ".hpp", ".hxx",
    ".cs",
    ".js", ".mjs", ".cjs",
    ".ts", ".tsx",
    ".php", ".phtml",
    ".rb",
    ".go",
    ".rs",
    ".swift",
    ".kt", ".kts",
    ".scala", ".sc",
    ".dart",
    ".r", ".R",
    ".m",
    ".jl",
    ".pl", ".pm",
    ".lua",
    ".sh", ".bash",
    ".ps1", ".psm1",
    ".vb",
    ".fs", ".fsi", ".fsx",
    ".mm",
    ".asm", ".s",
    ".f", ".f90", ".f95", ".f03", ".f08",
    ".cob", ".cbl",
    ".pas", ".pp",
    ".dpr",
    ".adb", ".ads",
    ".lisp", ".lsp",
    ".cl",
    ".scm", ".ss",
    ".pro",
    ".hs", ".lhs",
    ".erl", ".hrl",
    ".ex", ".exs",
    ".ml", ".mli",
    ".nim", ".nims",
    ".zig",
    ".cr",
    ".groovy", ".gvy", ".gy",
    ".cls", ".trigger",
    ".abap",
    ".sas",
    ".awk",
    ".tcl",
    ".vhd", ".vhdl",
    ".v", ".vh",
    ".sv", ".svh",
    ".vi",
    ".st",
    ".elm",
    ".purs",
    ".re", ".rei",
    ".rkt",
    ".hack", ".hh",
    ".sol",
    ".move",
    ".vala", ".vapi",
    ".coffee",
    ".as",
    ".cfm", ".cfc",
    ".bal",
    ".xojo_code",
    ".pony",
    ".d",
    ".e",
    ".io",
    ".factor",
    ".fth",
    ".ps",
    ".html", ".htm",
    ".css",
    ".sass", ".scss",
    ".less",
    ".xml",
    ".json",
    ".yaml", ".yml",
    ".sql",
    ".pls",
    ".jsx",
    ".sh",
    ".ps1",
    ".bat",
    ".cmd"
]

IGNORE_DIRS = [
    "node_modules",
    ".git",
    "__pycache__",
    "venv",
    "dist",
    "build"
]


def generate_repository_context(repo_path):

    context = []

    for root, dirs, files in os.walk(repo_path):

        dirs[:] = [
            d for d in dirs
            if d not in IGNORE_DIRS
        ]

        for file in files:

            if not file.endswith(
                tuple(ALLOWED_EXTENSIONS)
            ):
                continue

            path = os.path.join(root, file)

            try:
                with open(
                    path,
                    "r",
                    encoding="utf-8",
                    errors="ignore"
                ) as f:

                    content = f.read()

                    context.append(
                        f"\nFILE: {path}\n"
                        f"{content[:3000]}"
                    )

            except Exception:
                pass

    return "\n".join(context)