from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "build_readme.py"
SPEC = importlib.util.spec_from_file_location("build_readme", SCRIPT_PATH)
build_readme = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules["build_readme"] = build_readme
SPEC.loader.exec_module(build_readme)


class BuildReadmeTests(unittest.TestCase):
    def test_format_meta_with_github_fields(self) -> None:
        meta = build_readme.RepoMeta(
            language="Python",
            stars=12,
            pushed_at="2026-07-04T16:24:23Z",
            archived=False,
        )

        self.assertEqual(build_readme.format_meta(meta), "Python · ★ 12 · 更新 2026-07-04")

    def test_format_meta_without_network_data(self) -> None:
        self.assertEqual(build_readme.format_meta(None), "GitHub 数据暂不可用")

    def test_render_replaces_all_placeholders(self) -> None:
        config = {
            "profile": {
                "name": "测试用户",
                "intro": ["第一段。", "第二段。"],
                "focus": ["**方向**：说明。"],
                "principles": ["原则。"],
                "tech": ["Python", "Shell"],
            },
            "github": {"owner": "example"},
            "featured_projects": [
                {
                    "label": "测试场景",
                    "repo": "demo",
                    "title": "Demo",
                    "summary": "说明。",
                }
            ],
            "other_projects": [],
        }
        template = "# {{PROFILE_NAME}}\n\n{{INTRO_BLOCK}}\n\n{{FOCUS_LIST}}\n\n{{FEATURED_TABLE}}\n\n{{OTHER_PROJECTS}}\n\n{{PRINCIPLES_LIST}}\n\n{{TECH_LIST}}\n"

        rendered = build_readme.render(config, template, {"demo": None})

        self.assertIn("# 测试用户", rendered)
        self.assertIn("[Demo](https://github.com/example/demo)", rendered)
        self.assertNotIn("{{", rendered)
        self.assertNotIn("}}", rendered)


if __name__ == "__main__":
    unittest.main()
