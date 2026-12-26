# 初版分类基线 · 附录 50 篇论文实测

在本机对 50 篇 arXiv PDF 进行归档和检索。共 1672 页，其中 1672 页有可索引内容，共生成 4699 个片段。分类一致率为 **30/50 (60.0%)**，检索首位命中 **45/50 (90.0%)**，前三位命中 **48/50 (96.0%)**。

![本机评测汇总](baseline.png)

## 评测设计

- 先固定[题目和参考分组](cases.csv)，再评测。附录只提供方向和排列次序。将第 1–10、11–20、21–30、31–40、41–44、45–50 篇分别归为计算机视觉、自然语言处理、多模态学习、生成模型、强化学习和具身智能。这是推定分组，跨领域论文可能同时符合多个方向。
- 分类调用与批量整理相同的函数，Qwen2.5 7B 从六个主题中选一项。输入取自前两段的前 2400 字符，未提供参考标签、文件名或查询。每篇仅记录第一次成功归档的类别，不按参考分组改写结果。
- 为每篇论文预先拟定一道中文问题，目标为对应的 arXiv 编号。使用 qwen3-embedding:0.6b 在独立的 50 篇库中搜索，不按预测主题过滤。按每篇最高片段相似度排序，统计目标编号是否出现在前一位或前三位。只衡量指定论文的排名，不验证返回片段是否完整回答问题。
- 使用 Windows、i7-12700H、RTX 3070 Laptop 8 GB、Ollama 0.40.25。个人论文和 COCO128 未加入本轮检索。模型输出、论文修订版和推理环境变化可能影响复测结果。

## 分方向统计

| 参考方向 | 分类一致 | Top-1 | Top-3 |
|---|---:|---:|---:|
| 计算机视觉 | 10/10 (100.0%) | 8/10 (80.0%) | 9/10 (90.0%) |
| 自然语言处理 | 2/10 (20.0%) | 9/10 (90.0%) | 10/10 (100.0%) |
| 多模态学习 | 6/10 (60.0%) | 8/10 (80.0%) | 9/10 (90.0%) |
| 生成模型 | 8/10 (80.0%) | 10/10 (100.0%) | 10/10 (100.0%) |
| 强化学习 | 3/4 (75.0%) | 4/4 (100.0%) | 4/4 (100.0%) |
| 具身智能 | 1/6 (16.7%) | 6/6 (100.0%) | 6/6 (100.0%) |
| 合计 | 30/50 (60.0%) | 45/50 (90.0%) | 48/50 (96.0%) |

## 分类混淆矩阵

行表示参考方向，列表示预测方向。对角线是与参考分组一致的数量。

| 参考方向 | 计算机视觉 | 自然语言处理 | 多模态学习 | 生成模型 | 强化学习 | 具身智能 |
|---|---:|---:|---:|---:|---:|---:|
| 计算机视觉 | **10** | 0 | 0 | 0 | 0 | 0 |
| 自然语言处理 | 1 | **2** | 1 | 5 | 1 | 0 |
| 多模态学习 | 3 | 1 | **6** | 0 | 0 | 0 |
| 生成模型 | 2 | 0 | 0 | **8** | 0 | 0 |
| 强化学习 | 0 | 0 | 0 | 1 | **3** | 0 |
| 具身智能 | 4 | 0 | 1 | 0 | 0 | **1** |

## 分类分歧

| 论文 | 参考 | 预测 |
|---|---|---|
| [Attention Is All You Need](https://arxiv.org/abs/1706.03762) | 自然语言处理 | 生成模型 |
| [Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165) | 自然语言处理 | 生成模型 |
| [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://arxiv.org/abs/1908.10084) | 自然语言处理 | 生成模型 |
| [Dense Passage Retrieval for Open-Domain Question Answering](https://arxiv.org/abs/2004.04906) | 自然语言处理 | 计算机视觉 |
| [The Llama 3 Herd of Models](https://arxiv.org/abs/2407.21783) | 自然语言处理 | 多模态学习 |
| [DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning](https://arxiv.org/abs/2501.12948) | 自然语言处理 | 强化学习 |
| [Qwen3 Technical Report](https://arxiv.org/abs/2505.09388) | 自然语言处理 | 生成模型 |
| [DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence](https://arxiv.org/abs/2606.19348) | 自然语言处理 | 生成模型 |
| [Learning Transferable Visual Models From Natural Language Supervision](https://arxiv.org/abs/2103.00020) | 多模态学习 | 计算机视觉 |
| [Sigmoid Loss for Language Image Pre-Training](https://arxiv.org/abs/2303.15343) | 多模态学习 | 计算机视觉 |
| [Florence-2: Advancing a Unified Representation for a Variety of Vision Tasks](https://arxiv.org/abs/2311.06242) | 多模态学习 | 计算机视觉 |
| [GPT-4 Technical Report](https://arxiv.org/abs/2303.08774) | 多模态学习 | 自然语言处理 |
| [Scalable Diffusion Models with Transformers](https://arxiv.org/abs/2212.09748) | 生成模型 | 计算机视觉 |
| [Mage-Flow: An Efficient Native-Resolution Foundation Model for Image Generation and Editing](https://arxiv.org/abs/2607.19064) | 生成模型 | 计算机视觉 |
| [World Models](https://arxiv.org/abs/1803.10122) | 强化学习 | 生成模型 |
| [RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control](https://arxiv.org/abs/2307.15818) | 具身智能 | 计算机视觉 |
| [OpenVLA: An Open-Source Vision-Language-Action Model](https://arxiv.org/abs/2406.09246) | 具身智能 | 多模态学习 |
| [π₀: A Vision-Language-Action Flow Model for General Robot Control](https://arxiv.org/abs/2410.24164) | 具身智能 | 计算机视觉 |
| [V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning](https://arxiv.org/abs/2506.09985) | 具身智能 | 计算机视觉 |
| [V-JEPA 2.1: Unlocking Dense Features in Video Self-Supervised Learning](https://arxiv.org/abs/2603.14482) | 具身智能 | 计算机视觉 |

## 检索未排首位的题目

| 问题 | 目标 | 排名 | 首位结果 |
|---|---|---:|---|
| 如何把图像切成固定大小的块当作词元做分类？ | [An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale](https://arxiv.org/abs/2010.11929) | 13 | SAM 3: Segment Anything with Concepts |
| 怎样通过点击或框选提示分割任意物体？ | [Segment Anything](https://arxiv.org/abs/2304.02643) | 2 | SAM 3: Segment Anything with Concepts |
| 开源的四千亿参数多语言模型家族是如何训练和对齐的？ | [The Llama 3 Herd of Models](https://arxiv.org/abs/2407.21783) | 3 | Qwen3 Technical Report |
| 如何利用自动生成的视觉对话指令训练通用图像聊天助手？ | [Visual Instruction Tuning](https://arxiv.org/abs/2304.08485) | 2 | BLIP: Bootstrapping Language-Image Pre-training for Unified Vision-Language Understanding and Generation |
| 哪份技术报告介绍了在模拟律师资格考试上表现优异的多模态大模型？ | [GPT-4 Technical Report](https://arxiv.org/abs/2303.08774) | 4 | The Llama 3 Herd of Models |

## 复查与复现

[完整结果表](baseline.csv)记录每题的目标、实际分类、目标排名、目标命中页和前三名编号。具体命令见 [README](../README.md)。
