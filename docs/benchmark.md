# 附录 50 篇论文实测

在本机对 50 篇 arXiv PDF 进行归档和检索。共 1672 页，其中 1672 页有可索引内容，共生成 4699 个片段。分类一致率为 **43/50 (86.0%)**，检索首位命中 **45/50 (90.0%)**，前三位命中 **48/50 (96.0%)**。

![本机评测汇总](benchmark.png)

## 评测设计

- 先固定[题目和参考分组](cases.csv)，再评测。附录只提供方向和排列次序。将第 1–10、11–20、21–30、31–40、41–44、45–50 篇分别归为计算机视觉、自然语言处理、多模态学习、生成模型、强化学习和具身智能。这是推定分组，跨领域论文可能同时符合多个方向。
- 新版从首页的字号与位置估计标题，在前三页定位中英文摘要。43 篇识别到摘要标记，7 篇回退到正文开头。向量模型按论文与六个主题说明的相似度排序，Qwen2.5 7B 阅读所有候选并做最终选择。未提供逐篇参考标签、路径、文件名或查询。主题说明与提示词见 [classification.py](../classification.py)。
- 为每篇论文预先拟定一道中文问题，目标为对应的 arXiv 编号。使用 qwen3-embedding:0.6b 在独立的 50 篇库中搜索，不按预测主题过滤。按每篇最高片段相似度排序，统计目标编号是否出现在前一位或前三位。只衡量指定论文的排名，不验证返回片段是否完整回答问题。
- 使用 Windows、i7-12700H、RTX 3070 Laptop 8 GB、Ollama 0.40.25。个人论文和 COCO128 未加入本轮检索。模型输出、论文修订版和推理环境变化可能影响复测结果。

## 与初版及向量方法对照

| 输入和决策方式 | 与分组一致 |
| --- | ---: |
| 初版正文开头 + Qwen2.5 | 30/50 |
| 新版标题和摘要 + 主题说明向量排序，直接取第一名 | 43/50 |
| 新版标题和摘要 + 主题说明向量排序 + Qwen2.5 最终决策 | 43/50 |

与[初版](baseline.md)相比，14 篇从分歧变为一致，1 篇反向变化（SAM 3 从计算机视觉转为多模态学习）。29 篇始终一致，6 篇两次都与分组有差异。

向量首选和最终分类有 7 篇不同。大模型将其中 3 篇改为与参考一致，另有 3 篇反向变化，剩余 1 篇两者均与参考不同。[三种方法的逐篇对照](comparison.csv)可用于复查。这组数据未显示增加大模型决策能进一步提高总体一致率。标题提取、主题说明、向量排序与提示词同时变化，不能把整体提升单独归因于某一步。

本轮根据初版分歧调整过主题描述，沿用相同的 50 篇进行开发集复测。参考标签由顺序推定，没有独立测试集。检索问题保持不变。具身智能中 RT-2 与 OpenVLA 都被归入多模态学习，说明机器人控制这一应用与视觉语言方法仍容易混淆。

## 分方向统计

| 参考方向 | 分类一致 | Top-1 | Top-3 |
|---|---:|---:|---:|
| 计算机视觉 | 9/10 (90.0%) | 8/10 (80.0%) | 9/10 (90.0%) |
| 自然语言处理 | 9/10 (90.0%) | 9/10 (90.0%) | 10/10 (100.0%) |
| 多模态学习 | 8/10 (80.0%) | 8/10 (80.0%) | 9/10 (90.0%) |
| 生成模型 | 10/10 (100.0%) | 10/10 (100.0%) | 10/10 (100.0%) |
| 强化学习 | 4/4 (100.0%) | 4/4 (100.0%) | 4/4 (100.0%) |
| 具身智能 | 3/6 (50.0%) | 6/6 (100.0%) | 6/6 (100.0%) |
| 合计 | 43/50 (86.0%) | 45/50 (90.0%) | 48/50 (96.0%) |

## 分类混淆矩阵

行表示参考方向，列表示预测方向。对角线是与参考分组一致的数量。

| 参考方向 | 计算机视觉 | 自然语言处理 | 多模态学习 | 生成模型 | 强化学习 | 具身智能 |
|---|---:|---:|---:|---:|---:|---:|
| 计算机视觉 | **9** | 0 | 1 | 0 | 0 | 0 |
| 自然语言处理 | 0 | **9** | 0 | 0 | 1 | 0 |
| 多模态学习 | 1 | 1 | **8** | 0 | 0 | 0 |
| 生成模型 | 0 | 0 | 0 | **10** | 0 | 0 |
| 强化学习 | 0 | 0 | 0 | 0 | **4** | 0 |
| 具身智能 | 0 | 0 | 2 | 1 | 0 | **3** |

## 分类分歧

| 论文 | 参考 | 预测 |
|---|---|---|
| [SAM 3: Segment Anything with Concepts](https://arxiv.org/abs/2511.16719) | 计算机视觉 | 多模态学习 |
| [DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning](https://arxiv.org/abs/2501.12948) | 自然语言处理 | 强化学习 |
| [Sigmoid Loss for Language Image Pre-Training](https://arxiv.org/abs/2303.15343) | 多模态学习 | 自然语言处理 |
| [Florence-2: Advancing a Unified Representation for a Variety of Vision Tasks](https://arxiv.org/abs/2311.06242) | 多模态学习 | 计算机视觉 |
| [RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control](https://arxiv.org/abs/2307.15818) | 具身智能 | 多模态学习 |
| [OpenVLA: An Open-Source Vision-Language-Action Model](https://arxiv.org/abs/2406.09246) | 具身智能 | 多模态学习 |
| [V-JEPA 2.1: Unlocking Dense Features in Video Self-Supervised Learning](https://arxiv.org/abs/2603.14482) | 具身智能 | 生成模型 |

## 检索未排首位的题目

| 问题 | 目标 | 排名 | 首位结果 |
|---|---|---:|---|
| 如何把图像切成固定大小的块当作词元做分类？ | [An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale](https://arxiv.org/abs/2010.11929) | 13 | SAM 3: Segment Anything with Concepts |
| 怎样通过点击或框选提示分割任意物体？ | [Segment Anything](https://arxiv.org/abs/2304.02643) | 2 | SAM 3: Segment Anything with Concepts |
| 开源的四千亿参数多语言模型家族是如何训练和对齐的？ | [The Llama 3 Herd of Models](https://arxiv.org/abs/2407.21783) | 3 | Qwen3 Technical Report |
| 如何利用自动生成的视觉对话指令训练通用图像聊天助手？ | [Visual Instruction Tuning](https://arxiv.org/abs/2304.08485) | 2 | BLIP: Bootstrapping Language-Image Pre-training for Unified Vision-Language Understanding and Generation |
| 哪份技术报告介绍了在模拟律师资格考试上表现优异的多模态大模型？ | [GPT-4 Technical Report](https://arxiv.org/abs/2303.08774) | 4 | The Llama 3 Herd of Models |

## 复查与复现

[完整结果表](results.csv)记录每题的目标、实际分类、目标排名、目标命中页和前三名编号。具体命令见 [README](../README.md)。
