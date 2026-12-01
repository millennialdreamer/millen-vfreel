# millen-vfreel

把一个热点或一篇稿子做成 30–90 秒竖屏解说短片。画面全部由代码生成（Remotion），不用 AI 生图、生视频。

- 做片、改片：读 `.claude/skills/millen-vfreel/SKILL.md`，照七步做。规矩只写在技能那几页，程序里不另抄一份；改规矩只改那几页。
- 第一次用：`./setup.sh`，再 `./vf doctor`。
- 跑测试：`.venv/bin/python -m pytest tests -q`。
- 钥匙（各家配音接口的）只放在 `~/.config/vidfactory/` 下各人自己的文件里，不进仓库、不进对话、不打印。
- 成片不自动发布；上传由人手动做，并按平台要求勾选「内容由 AI 生成」。
- 配音只用自己的声音、已获授权的声音，或各家官方接口提供的音色。
