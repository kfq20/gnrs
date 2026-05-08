# AI-town 典型 AOG 树形实例图索引

本文件由 `examples/export_ai_town_aog_artifacts.py` 生成。当前 SVG 是真实 AOG 树结构图，不是流程框图：ROOT → ClauseAND → Scope/Trigger/Norm/Evidence/Procedure → 候选组 → terminal。

| 目标 | 树形 SVG | 摘要 JSON | real grounding | direct | inferred | missing |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| AITOWN-G001 parcel_room_package_handoff | `aitown-g001-aog.svg` | `aitown-g001-aog-summary.json` | 0.912 | 15 | 5 | 0 |
| AITOWN-G002 toy_room_shared_toy_return | `aitown-g002-aog.svg` | `aitown-g002-aog-summary.json` | 0.897 | 12 | 5 | 0 |
| AITOWN-G005 private_room_entry_permission | `aitown-g005-aog.svg` | `aitown-g005-aog-summary.json` | 0.905 | 16 | 6 | 0 |

三张树分别覆盖任务交接、共享资源、公私边界三类儿童世界治理问题。它们展示的是 selected AOG 的实际父子层级：蓝色 AND 节点表示子项共同成立，橙色 OR 节点表示候选分支选择，绿色 terminal 表示最终进入条款的结构化内容，紫色节点表示参数绑定。
