#!/usr/bin/env python3
"""Generate the profile README SVG sections and README.md from scripts/profile.json.

GitHub strips custom CSS from README markdown, so each section is rendered as a
local SVG panel (dark observability theme) that GitHub serves through Camo.

Usage: python3 scripts/build_readme.py
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "scripts" / "profile.json").read_text(encoding="utf-8"))
ASSETS = ROOT / "assets"

W = 880
PAD = 18
BG = "#0d1117"
PANEL = "#161b22"
LINE = "#30363d"
LINE_SOFT = "#21262d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
EMERALD = "#3fb950"
CYAN = "#58a6ff"
AMBER = "#d29922"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

COL_NAME = 18
COL_SCOPE = 232
COL_STACK = 648
COL_END = 862  # right edge for right-aligned values
SCOPE_W = COL_STACK - COL_SCOPE - 16
MATRIX_LABEL_X = 18
MATRIX_VALUE_X = 168
MATRIX_W = COL_END - MATRIX_VALUE_X


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def sans_width(text: str, size: float, weight: int = 400) -> float:
    ratio = 0.54 if weight >= 600 else 0.52
    return len(text) * size * ratio


def mono_width(text: str, size: float, letter_spacing: float = 0.0) -> float:
    return len(text) * (size * 0.6 + letter_spacing)


def wrap(text: str, max_w: float, size: float, weight: int = 400) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if sans_width(candidate, size, weight) <= max_w or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def text(x, y, content, *, size=14, weight=400, fill=TEXT, family="sans", anchor="start", ls=0.0, extra=""):
    font = SANS if family == "sans" else MONO
    attrs = [
        f'x="{x}"',
        f'y="{y}"',
        f'font-family="{font}"',
        f'font-size="{size}"',
        f'fill="{fill}"',
    ]
    if weight != 400:
        attrs.append(f'font-weight="{weight}"')
    if anchor != "start":
        attrs.append(f'text-anchor="{anchor}"')
    if ls:
        attrs.append(f'letter-spacing="{ls}"')
    if extra:
        attrs.append(extra)
    return f'<text {" ".join(attrs)}>{esc(content)}</text>'


def label_bar(title: str, y: int) -> list[str]:
    label = title.upper()
    width = mono_width(label, 11.5, 1.6)
    return [
        text(2, y, label, size=11.5, weight=600, fill=MUTED, family="mono", ls=1.6),
        f'<line x1="{2 + width + 10:.1f}" y1="{y - 5}" x2="{W}" y2="{y - 5}" stroke="{LINE}" stroke-width="1"/>',
    ]


def panel_rect(top: int, height: int) -> str:
    return (
        f'<rect x="0.5" y="{top + 0.5}" width="{W - 1}" height="{height - 1}" rx="10" '
        f'fill="{PANEL}" stroke="{LINE}" stroke-width="1"/>'
    )


def svg_document(height: int, title: str, body: list[str]) -> str:
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="{esc(title)}">',
            f"  <title>{esc(title)}</title>",
            f'  <rect width="{W}" height="{height}" fill="{BG}"/>',
            *("  " + line for line in body),
            "</svg>",
            "",
        ]
    )


def build_core_services() -> tuple[str, str]:
    rows = DATA["core_services"]
    body: list[str] = []
    label_y = 17
    panel_top = 32
    body.extend(label_bar("Core services", label_y))

    # measure rows
    measured = []
    for row in rows:
        lines = wrap(row["scope"], SCOPE_W, 14)
        row_h = 14 + len(lines) * 18 + 14
        measured.append((row, lines, row_h))
    panel_h = 38 + sum(m[2] for m in measured) + 14

    body.append(panel_rect(panel_top, panel_h))

    header_y = panel_top + 26
    body.append(text(COL_NAME, header_y, "SERVICE", size=10.5, weight=600, fill=MUTED, family="mono", ls=1.05))
    body.append(text(COL_SCOPE, header_y, "SCOPE", size=10.5, weight=600, fill=MUTED, family="mono", ls=1.05))
    body.append(text(COL_STACK, header_y, "STACK", size=10.5, weight=600, fill=MUTED, family="mono", ls=1.05))
    body.append(text(COL_END, header_y, "IMPACT", size=10.5, weight=600, fill=MUTED, family="mono", ls=1.05, anchor="end"))
    top = panel_top + 38
    body.append(f'<line x1="{COL_NAME}" y1="{top}" x2="{COL_END}" y2="{top}" stroke="{LINE}" stroke-width="1"/>')

    for index, (row, lines, row_h) in enumerate(measured):
        base = top + 27
        body.append(text(COL_NAME, base, row["name"], size=14, weight=600))
        for i, line in enumerate(lines):
            body.append(text(COL_SCOPE, base + i * 18, line, size=14))
        body.append(text(COL_STACK, base, row["stack"], size=12, fill=MUTED, family="mono"))
        tone = AMBER if row.get("tone") == "amber" else EMERALD
        body.append(text(COL_END, base, row["impact"], size=12, fill=tone, family="mono", anchor="end"))
        top += row_h
        if index < len(measured) - 1:
            body.append(f'<line x1="{COL_NAME}" y1="{top - 0.5}" x2="{COL_END}" y2="{top - 0.5}" stroke="{LINE_SOFT}" stroke-width="1"/>')

    # hide the final hairline by stopping the rule 1px short of the panel bottom
    height = panel_top + panel_h + 8
    alt = "Core services. " + "; ".join(
        f'{r["name"]}: {r["scope"]} (stack {r["stack"]}, impact {r["impact"]})' for r in rows
    )
    return svg_document(height, alt, body), alt


def build_repository_header() -> tuple[str, str]:
    body: list[str] = []
    body.extend(label_bar("Public repositories", 17))
    card_top = 32
    card_h = 44
    body.append(panel_rect(card_top, card_h))
    header_y = card_top + 28
    body.append(text(COL_NAME, header_y, "REPOSITORY", size=10.5, weight=600, fill=MUTED, family="mono", ls=1.05))
    body.append(text(COL_SCOPE, header_y, "SCOPE", size=10.5, weight=600, fill=MUTED, family="mono", ls=1.05))
    body.append(text(COL_STACK, header_y, "STACK", size=10.5, weight=600, fill=MUTED, family="mono", ls=1.05))
    body.append(text(COL_END, header_y, "UPDATED", size=10.5, weight=600, fill=MUTED, family="mono", ls=1.05, anchor="end"))
    height = card_top + card_h + 8
    alt = "Public repositories table header: repository, scope, stack, updated"
    return svg_document(height, alt, body), alt


def build_repository_rows() -> list[tuple[str, str, str, str]]:
    """One clickable card per repository: (relative path, file name, svg, alt)."""
    files = []
    for index, row in enumerate(DATA["repositories"], start=1):
        lines = wrap(row["scope"], SCOPE_W, 14)
        row_h = 14 + len(lines) * 18 + 14
        body = [panel_rect(0, row_h)]
        base = 27
        body.append(text(COL_NAME, base, row["name"], size=14, weight=600, fill=CYAN))
        if row["stars"]:
            star_x = COL_NAME + sans_width(row["name"], 14, 600) + 8
            body.append(text(round(star_x), base, f'★ {row["stars"]}', size=11.5, weight=600, fill=EMERALD, family="mono"))
        for i, line in enumerate(lines):
            body.append(text(COL_SCOPE, base + i * 18, line, size=14))
        body.append(text(COL_STACK, base, row["stack"], size=12, fill=MUTED, family="mono"))
        body.append(text(COL_END, base, row["updated"], size=12, fill=MUTED, family="mono", anchor="end"))
        alt = (
            f'{row["name"]}{" ★ " + str(row["stars"]) if row["stars"] else ""}: '
            f'{row["scope"]} — {row["stack"]}, updated {row["updated"]}'
        )
        slug = "".join(ch if ch.isalnum() else "-" for ch in row["name"].lower()).strip("-")
        filename = f"{index:02d}-{slug}.svg"
        files.append((f"repositories/{filename}", filename, svg_document(row_h, alt, body), alt))
    return files


def build_stack_matrix() -> tuple[str, str]:
    rows = DATA["stack_matrix"]
    body: list[str] = []
    body.extend(label_bar("Stack matrix", 17))
    panel_top = 32

    measured = []
    for row in rows:
        lines = wrap(row["stack"], MATRIX_W, 14)
        row_h = 10 + len(lines) * 18 + 10
        measured.append((row, lines, row_h))
    panel_h = 16 + sum(m[2] for m in measured) + 14

    body.append(panel_rect(panel_top, panel_h))

    top = panel_top + 16
    for index, (row, lines, row_h) in enumerate(measured):
        base = top + 24
        body.append(text(MATRIX_LABEL_X, base, row["layer"].upper(), size=11, weight=600, fill=CYAN, family="mono", ls=1.1))
        lead = row.get("lead")
        for i, line in enumerate(lines):
            y = base + i * 18
            if lead and i == 0 and line.startswith(lead):
                rest = line[len(lead):]
                font = SANS
                body.append(
                    f'<text x="{MATRIX_VALUE_X}" y="{y}" font-family="{font}" font-size="14" fill="{TEXT}">'
                    f'<tspan fill="{EMERALD}">{esc(lead)}</tspan>{esc(rest)}</text>'
                )
            else:
                body.append(text(MATRIX_VALUE_X, y, line, size=14))
        top += row_h
        if index < len(measured) - 1:
            body.append(f'<line x1="{MATRIX_LABEL_X}" y1="{top - 0.5}" x2="{COL_END}" y2="{top - 0.5}" stroke="{LINE_SOFT}" stroke-width="1"/>')

    height = panel_top + panel_h + 8
    alt = "Stack matrix. " + "; ".join(f'{r["layer"]}: {r["stack"]}' for r in rows)
    return svg_document(height, alt, body), alt


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    repo_dir = ASSETS / "repositories"
    repo_dir.mkdir(parents=True, exist_ok=True)
    for stale in [ASSETS / "section-repositories.svg"]:
        if stale.exists():
            stale.unlink()
    for stale in repo_dir.glob("*.svg"):
        stale.unlink()

    core_svg, core_alt = build_core_services()
    repos_header_svg, repos_header_alt = build_repository_header()
    repo_rows = build_repository_rows()
    stack_svg, stack_alt = build_stack_matrix()

    (ASSETS / "section-core-services.svg").write_text(core_svg, encoding="utf-8")
    (ASSETS / "repositories-header.svg").write_text(repos_header_svg, encoding="utf-8")
    for path, _filename, svg, _alt in repo_rows:
        (ASSETS / path).write_text(svg, encoding="utf-8")
    (ASSETS / "section-stack-matrix.svg").write_text(stack_svg, encoding="utf-8")

    header_alt = (
        "Lucas Martín Sastre — Senior Backend Engineer · PHP Architect · TMS & API Integrations Specialist · "
        "Available for senior backend roles · Building since 2007 · Santa Fe, Argentina"
    )

    def block(src: str, alt: str) -> str:
        return (
            '<div align="center">\n'
            f'  <img src="./assets/{src}" alt="{esc(alt)}" width="{W}">\n'
            "</div>"
        )

    def link_block(src: str, alt: str, url: str) -> str:
        return (
            '<div align="center">\n'
            f'  <a href="{url}"><img src="./assets/{src}" alt="{esc(alt)}" width="{W}"></a>\n'
            "</div>"
        )

    repository_blocks = [
        link_block(
            path,
            alt,
            f'https://github.com/oniricosistemas/{DATA["repositories"][i]["name"]}',
        )
        for i, (path, _filename, _svg, alt) in enumerate(repo_rows)
    ]

    readme = "\n\n".join(
        [
            block("status-header.svg", header_alt),
            block("section-core-services.svg", core_alt),
            block("repositories-header.svg", repos_header_alt),
            *repository_blocks,
            f'<sub>{DATA["note"]}</sub>',
            block("section-stack-matrix.svg", stack_alt),
            "---",
            "**Contact** · [linkedin.com/in/lmsastre](https://www.linkedin.com/in/lmsastre) · "
            "[lmsastre@gmail.com](mailto:lmsastre@gmail.com)",
            "",
        ]
    )
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(
        "written: assets/section-core-services.svg, assets/repositories-header.svg, "
        f"assets/repositories/*.svg ({len(repo_rows)} rows), assets/section-stack-matrix.svg, README.md"
    )


if __name__ == "__main__":
    main()
