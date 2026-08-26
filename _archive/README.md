# _archive — 历史版本归档

**原则**：归档 = 保留历史但退出主工作区。此目录文件不删，需要时可回溯。

## scripts/
- `final_mix2.py` — 成片 v2（9段静音拼接），已被 v4_final 取代
- `final_mix_v4.py` — 成片 v4 初版，已被 final_mix_v4_final.py 取代
- `merge_gpt.py` / `synth_gpt9.py` / `synth_s1_pause.py` — GPT-SoVITS 配音流程（已弃用，改用 edge-tts 云健）

## prompts/
轻便侠218 脚本迭代中间版（v3 → v4 → v4b → v4c → v4d → v4e → v4h → v4j），
及全部 webui 工作区状态文件（.state.json，临时产物，gitignore 已排除不再入库）。
**当前有效版本**：`prompts/轻便侠218_脚本v4l_修正7_分镜5.md`

## 根目录
- `备份_AutoDL旧仓库SKILL_20260819.md` — 旧仓库 SKILL 备份，主版本在 `SKILL.md`
