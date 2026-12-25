"""Turn docs/workspace.dsl into a web page that works without Structurizr.

    python3 scripts/architecture_site.py

needs Docker while it runs. The result, output/architecture/index.html, opens in any browser.
"""

from __future__ import annotations  # so that the older Python of macOS can run this too

import argparse
import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

REPO = Path(__file__).parent.parent
DOCS = REPO / "docs"
OUTPUT = REPO / "output" / "architecture"
IMAGE = "structurizr/structurizr:2026.10.26"

HEAD = """
    <title>Architecture of the personal AI podcast</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="robots" content="noindex">
    <style>
        body { padding-top: 48px; }
        #views { position: fixed; inset: 0 0 auto; z-index: 50; display: flex; gap: 4px; overflow-x: auto;
                 box-sizing: border-box; height: 48px;
                 padding: 6px 8px; font: 14px sans-serif; background: #ffffff; border-bottom: 1px solid #8a97a6; }
        #views a { padding: 8px; white-space: nowrap; color: #0b3a6b; }
        #targets { width: min(420px, 90vw); padding: 8px; font: 16px sans-serif; border: 1px solid #8a97a6;
                   border-radius: 8px; background: #ffffff; }
        #targets::backdrop { background: rgb(0 0 0 / 50%); }
        #targets a { display: block; padding: 12px; color: #0b3a6b; }
        @media (prefers-color-scheme: dark) {
            #targets { background: #222222; }
            #targets a { color: #a9cdf5; }
            #views { background: #111111; }
            #views a { color: #a9cdf5; }
        }
    </style>
    <script>
        // Structurizr only knows the double-click of a mouse, so two quick taps become one
        let last = { time: 0, x: 0, y: 0 };
        document.addEventListener("touchend", (event) => {
            const touch = event.changedTouches[0];
            const now = { time: Date.now(), x: touch.clientX, y: touch.clientY };
            const twice = now.time - last.time < 400 && Math.hypot(now.x - last.x, now.y - last.y) < 30;
            last = twice ? { time: 0, x: 0, y: 0 } : now;
            if (!twice || event.touches.length || !event.target.closest("svg")) return;
            event.preventDefault();
            event.target.dispatchEvent(new MouseEvent("dblclick", { bubbles: true, clientX: now.x, clientY: now.y }));
        }, { capture: true, passive: false });
    </script>
"""

END = """
<script>
    // Structurizr's list of targets cannot be used by touch, so they become links
    const structurizrList = openNavigationModal;
    openNavigationModal = (options, selected, handler) => {
        if (handler) return structurizrList(options, selected, handler);
        if (!options.length) return;
        const targets = document.createElement("dialog");
        targets.id = "targets";
        targets.setAttribute("aria-label", "Where to?");
        for (const { value, label } of options) {
            const link = document.createElement("a");
            link.href = value;
            if (!value.startsWith("#")) { link.target = "_blank"; link.rel = "noopener"; }
            link.textContent = label === value ? "Open " + value.split("/").pop() : label.replace(/ \\(#\\w+\\)$/, "");
            targets.append(link);
        }
        targets.addEventListener("click", () => targets.close());
        targets.addEventListener("close", () => targets.remove());
        document.body.append(targets);
        targets.showModal();
    };
</script>
"""


def for_the_web(model: str, decisions: list[str]) -> str:
    """The web page has no list of decisions, so these links lead to GitHub instead."""
    files = {int(name[:4]): name for name in decisions}
    model = re.sub(
        r"\{workspace\}/decisions#(\d+)", lambda link: f"${{CODE}}/docs/decisions/{files[int(link[1])]}", model
    )
    # Without this, every visit starts with a page about keyboard shortcuts
    return model.replace("    properties {\n", '    properties {\n        "structurizr.introduction" "false"\n', 1)


def views(model: str) -> list[tuple[str, str]]:
    """Key and title of every diagram, in the order of the numbers in the titles."""
    found = re.findall(r'"(\w+)" "[^"]*" \{\n\s+title "([^"]+)"', model)
    return sorted(found, key=lambda view: view[1])


def with_menu(page: str, model: str) -> str:
    links = "".join(f'<a href="#{key}">{html.escape(title)}</a>' for key, title in views(model))
    page = page.replace("<head>", "<head>" + HEAD, 1)
    menu = f'\n<nav id="views" aria-label="Diagrams">{links}</nav>'
    page = re.sub(r"<body[^>]*>", lambda body: body[0] + menu, page, count=1)
    # The diagram must fit below the menu
    return page.replace("return window.innerHeight;", "return window.innerHeight - 48;") + END


def build(output: Path, war: Path | None = None) -> None:
    model = (DOCS / "workspace.dsl").read_text(encoding="utf-8")
    work = Path(tempfile.mkdtemp())
    try:
        shutil.copytree(DOCS / "decisions", work / "decisions")
        (work / "site").mkdir()
        for path in (work, work / "site"):
            path.chmod(0o777)  # Structurizr runs as another user in its container
        names = [path.name for path in (work / "decisions").glob("[0-9]*.md")]
        (work / "workspace.dsl").write_text(for_the_web(model, names), encoding="utf-8")
        if war:
            command = ["java", "-jar", str(war.resolve())]
        else:
            command = ["docker", "run", "--rm", "-v", f"{work}:/usr/local/structurizr", IMAGE]
        subprocess.run([*command, "export", "-w", "workspace.dsl", "-f", "static", "-o", "site"], cwd=work, check=True)
        page = (work / "site" / "index.html").read_text(encoding="utf-8")
        shutil.rmtree(output, ignore_errors=True)
        shutil.copytree(work / "site", output)
        (output / "index.html").write_text(with_menu(page, model), encoding="utf-8")
    finally:
        # On Linux, some files belong to the user in the container and stay behind
        shutil.rmtree(work, ignore_errors=True)
    print(f"Open {output / 'index.html'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Turn the architecture model into a web page.")
    parser.add_argument("--war", type=Path, help="use this structurizr.war with Java 21 instead of Docker")
    build(OUTPUT, parser.parse_args().war)
