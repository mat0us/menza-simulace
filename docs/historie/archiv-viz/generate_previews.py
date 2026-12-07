"""Generuje samostatné offline stránky přímo, bez iframe/srcdoc.

Z nástroje visualize přebírá pouze vzhled. Data rozbalí Python před zápisem,
takže lokální náhled nevyžaduje DecompressionStream ani komunikaci rámců.
Fragmenty pro chat se nemění. Výsledky ani jejich přesnost se nemění.
"""
import base64
import gzip
import html
import json
import os
import re
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
RENDERER = Path(os.environ.get("MENZA_VISUALIZE_RENDERER",
    "/Users/mch/.codex/plugins/cache/openai-bundled/visualize/1.0.84/skills/visualize/scripts/render.py"))


def main():
    render = runpy.run_path(str(RENDERER))["render"]
    for source, targets in (("menza-3d.html", ("menza-3d-preview.html", "menza-preview.html")),):
        document = render(HERE / source, "MENDELU X · simulace provozu")
        match = re.search(r'data-srcdoc="([^"]*)"', document)
        frame = html.unescape(match[1])
        styles = "\n".join(re.findall(r'<style[^>]*>[\s\S]*?</style>', frame.split('</head>', 1)[0]))
        fragment = (HERE / source).read_text(encoding="utf-8")
        payload = re.search(r'(<script type="application/json" id="(?:space|menza)-dataset">)([\s\S]*?)(</script>)', fragment)
        data = json.loads(payload[2])
        if data.get("encoding") == "gzip-base64":
            data = json.loads(gzip.decompress(base64.b64decode(data["payload"])))
        data_text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
        fragment = fragment[:payload.start(2)] + data_text + fragment[payload.end(2):]
        # Statické značky jsou v dokumentu od začátku: ani chyba JS neskryje celý náhled.
        document = (HERE / "standalone-template.html").read_text(encoding="utf-8")
        document = document.replace("<!--BASE_STYLES-->", styles)
        document = document.replace("<!--STANDALONE_STATE-->", (HERE / "standalone_state.js").read_text(encoding="utf-8"))
        document = document.replace("<!--MENZA_FRAGMENT-->", fragment)
        assert not re.search(r'<(?:script|link|img)\b[^>]*(?:src|href)="https?://', document)
        assert "<iframe" not in document and "__CODEX_VISUALIZATION_WIDGET_STATE__" not in document
        for target in targets:
            (HERE / target).write_text(document, encoding="utf-8")
            print(HERE / target)


if __name__ == "__main__":
    main()
