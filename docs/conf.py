import json
import os
import re
import sys
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

from docutils import nodes
from myst_parser.config.main import MdParserConfig
from myst_parser.mdit_to_docutils.sphinx_ import SphinxRenderer
from myst_parser.parsers.mdit import create_md_parser
from sphinx import addnodes
from sphinx.application import Sphinx
from sphinx.pycode import ModuleAnalyzer
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "src"))

pkg_meta = tomllib.loads((_ROOT / "pyproject.toml").read_text())["project"]
project = str(pkg_meta["name"])

copyright = "2026, Kirill Lesovoy"
author = "Kirill Lesovoy"
version = str(pkg_meta["version"])
release = version


extensions = [
    "sphinx.ext.napoleon",
    "sphinx.ext.autodoc",
    "sphinx.ext.doctest",
    "sphinx.ext.todo",
    "sphinx.ext.coverage",
    "sphinx.ext.viewcode",
    "sphinx.ext.githubpages",
    "sphinx.ext.intersphinx",
    "myst_parser",
    "sphinx_design",
    "sphinx_copybutton",
    "sphinx_contributors",
    "sphinx_tabs.tabs",
    "sphinx_iconify",
    "sphinxcontrib.mermaid",
    "sphinx_sitemap",
    "sphinxext.opengraph",
]


html_baseurl = os.environ.get(
    "READTHEDOCS_CANONICAL_URL",
    "https://maxo.readthedocs.io/ru/latest/",
)
sitemap_url_scheme = "{link}"
sitemap_excludes = [
    "search.html",
    "genindex.html",
    "py-modindex.html",
    "_modules/index.html",
]
html_title = "maxo - Python-фреймворк для ботов MAX Bot API (max.ru)"
html_short_title = "maxo"


def _strip_modules_from_sitemap(app: Sphinx, exception: Exception | None) -> None:
    if exception is not None:
        return
    sitemap_path = Path(app.outdir) / "sitemap.xml"
    if not sitemap_path.exists():
        return
    text = sitemap_path.read_text(encoding="utf-8")
    text = re.sub(
        r"<url><loc>[^<]*?/_modules/[^<]*?</loc></url>",
        "",
        text,
    )
    sitemap_path.write_text(text, encoding="utf-8")


ogp_site_url = html_baseurl
ogp_site_name = "maxo"
ogp_image = (
    "https://raw.githubusercontent.com/K1rL3s/maxo/master/docs/_static/maxo-logo.png"
)
ogp_type = "website"
ogp_enable_meta_description = True
ogp_social_cards = {"enable": False}
ogp_custom_meta_tags = [
    '<meta name="twitter:card" content="summary_large_image" />',
    '<meta name="twitter:title" content="maxo - асинхронный Python-фреймворк '
    'для ботов MAX (max.ru)" />',
    '<meta name="twitter:description" content="Асинхронный Python-фреймворк для '
    "ботов мессенджера MAX (max.ru): long-polling, вебхуки, FSM, диалоги, "
    'фильтры, DI." />',
    f'<meta name="twitter:image" content="{ogp_image}" />',
    '<meta name="google-site-verification" '
    'content="gPFGk4DRJfpg-2xVsJl4y56gTzpLHRWQWBz6MtRRkkA" />',
    '<meta name="yandex-verification" content="7b5f951cc2512f1f" />',
]

napoleon_google_docstring = True
napoleon_include_special_with_doc = True
napoleon_use_admonition_for_examples = True
napoleon_use_admonition_for_notes = True
napoleon_use_admonition_for_references = True
napoleon_attr_annotations = True
napoleon_use_param = True
napoleon_use_ivar = True

autodoc_member_order = "bysource"
autodoc_typehints = "description"
autodoc_class_signature = "separated"
autodoc_default_options = {
    "undoc-members": True,
    "exclude-members": "__init__",
}


def setup(app: Sphinx) -> None:
    app.add_directive("api-markdown", _ApiMarkdown)
    app.connect("autodoc-process-docstring", fix_docstring, priority=400)
    app.connect("build-finished", _strip_modules_from_sitemap)
    app.connect("builder-inited", _refresh_changelog_from_github)


def fix_docstring(
    app: Sphinx,
    what: str,
    name: str,
    obj: object,
    options: object,
    lines: list[str],
) -> None:
    if not lines or not name.startswith("maxo."):
        return

    if isinstance(obj, type) and lines[0].startswith(f"{obj.__name__}("):
        lines[0] = f"``{lines[0]}``"
        return

    api = name.startswith(("maxo.bot.methods.", "maxo.types.", "maxo.enums."))
    if not api or what not in ("class", "attribute"):
        lines[:] = [re.sub(r"(?<!`)`([^`]+)`(?!`)", r"``\1``", line) for line in lines]
        return

    args: list[str] = []
    if isinstance(obj, type) and "Args:" in lines:
        start = lines.index("Args:")
        end = start + 1
        while end < len(lines) and lines[end].startswith(" "):
            end += 1
        fields = ModuleAnalyzer.for_module(obj.__module__).find_attr_docs()
        for arg in re.split(r"\n(?=    \w+:)", "\n".join(lines[start + 1 : end])):
            key, _, description = arg.strip().partition(":")
            if description and (obj.__qualname__, key) not in fields:
                args.extend(arg.splitlines())
        del lines[start:end]

    markdown = []
    in_code = False
    for line in lines:
        if line.startswith("```"):
            if line == "```код":
                line = "```text"
            in_code = not in_code
        elif not in_code:
            line = re.sub(r"^(?: {4,}-|•) ", "- ", line)
            line = re.sub(r"^Источник: (https?://\S+)$", r"Источник: <\1>", line)
        markdown.append("    " + line)

    lines.clear()
    if any(line.strip() for line in markdown):
        lines.extend([".. api-markdown::", "", *markdown, ""])
    if args:
        lines.extend(["Args:", *args, ""])


intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "aiohttp": ("https://docs.aiohttp.org/en/stable/", None),
}

myst_enable_extensions = [
    "colon_fence",
    "deflist",
]
myst_heading_anchors = 3

set_type_checking_flag = True

language = "ru"

html_theme = "shibuya"

html_static_path = ["_static"]
html_extra_path = ["_extra"]


def _refresh_changelog_from_github(app: Sphinx | None = None) -> None:
    target = Path(__file__).parent / "pages" / "changelog.md"
    logger = logging.getLogger("maxo.changelog")
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def _fallback(reason: str) -> None:
        if target.exists():
            logger.info("[changelog] %s; using committed file", reason)
            return
        target.write_text(
            "# Changelog\n\n_(нет данных)_\n",
            encoding="utf-8",
        )

    try:
        req = urllib.request.Request(
            "https://api.github.com/repos/K1rL3s/maxo/releases?per_page=100",
            headers=headers,
        )
        with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310
            releases = json.load(resp)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        _fallback(f"fetch failed ({exc})")
        return

    if not isinstance(releases, list):
        _fallback(
            f"unexpected GitHub response: {type(releases).__name__}",
        )
        return

    def _shift(text: str) -> str:
        out: list[str] = []
        in_fence = False
        for line in text.splitlines():
            stripped = line.lstrip()
            if stripped.startswith(("```", "~~~")):
                in_fence = not in_fence
                out.append(line)
                continue
            if not in_fence:
                line = re.sub(r"^(#{1,5})(\s)", r"#\1\2", line)
            out.append(line)
        return "\n".join(out)

    dashes = dict.fromkeys((*range(0x2010, 0x2016), 0x2212), "-")

    parts = [
        "# Changelog\n",
        "История релизов автоматически собирается из "
        "[GitHub Releases](https://github.com/K1rL3s/maxo/releases) "
        "при каждой сборке документации.\n",
    ]
    for r in releases:
        if not isinstance(r, dict) or r.get("draft"):
            continue
        tag = r.get("tag_name", "")
        name = r.get("name") or tag
        published = (r.get("published_at") or "")[:10]
        html_url = r.get("html_url", "")
        body = (r.get("body") or "").strip()
        body = _shift(body).translate(dashes) if body else "_(нет описания)_"
        title = name.translate(dashes)
        suffix = f" - {published}" if published else ""
        parts.append(f"\n## [{title}]({html_url}){suffix}\n")
        parts.append(body)
        parts.append("")
    target.write_text("\n".join(parts), encoding="utf-8")
    logger.info("[changelog] wrote %d releases -> %s", len(releases), target.name)


html_logo = "_static/maxo-logo.png"

html_favicon = "_static/maxo-logo.png"

html_theme_options = {
    "github_url": "https://github.com/K1rL3s/maxo",
    "readthedocs_url": "https://maxo.readthedocs.io",
    "globaltoc_expand_depth": 2,
    "nav_links": [
        {
            "title": "PyPI",
            "url": "https://pypi.org/project/maxo/",
        },
        {
            "title": "DeepWiki",
            "url": "https://deepwiki.com/K1rL3s/maxo",
        },
    ],
    "accent_color": "green",
    "dark_logo": "_static/maxo-logo.png",
}

html_context = {
    "source_type": "github",
    "source_user": "K1rL3s",
    "source_repo": "maxo",
    "source_version": "master",
}


class _ApiMarkdown(SphinxDirective):
    has_content = True

    def run(self) -> list[nodes.Node]:
        content = nodes.container()
        parser = create_md_parser(MdParserConfig(commonmark_only=True), SphinxRenderer)
        parser.disable("wordcount")
        parser.options.update(document=self.state.document, current_node=content)
        parser.render("\n".join(self.content))
        for rule in list(content.findall(nodes.transition)):
            html = nodes.raw("", '<hr class="docutils" />\n', format="html")
            text = nodes.paragraph("", "* * *")
            rule.replace_self(
                [
                    addnodes.only("", html, expr="format_html"),
                    addnodes.only("", text, expr="not format_html"),
                ],
            )
        return list(content.children)
