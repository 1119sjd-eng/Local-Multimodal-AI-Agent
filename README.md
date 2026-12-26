# 本地多模态文献与图像助手

用自然语言查找 PDF 或照片，查看命中页码和原文片段，按自定义主题归档论文。Python 命令行调用本机 Ollama，SQLite 保存索引。本文后半部分为实验演示报告。

## 安装与启动

实验使用 Windows、Python 3.11.7、Ollama 0.40.25、i7-12700H、约 16 GB 内存和 RTX 3070 Laptop 8 GB。选择 0.6B 嵌入模型、2B 视觉模型和 7B 分类模型，分阶段运行以降低显存占用。无需单独安装 PyTorch 或 CUDA Python 包。

先安装并启动 [Ollama](https://ollama.com/download)。如果没有后台服务，在单独终端运行 `ollama serve`。在项目根目录用 PowerShell 执行以下命令，确认所用解释器是 Python 3.11。

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen3-embedding:0.6b
ollama pull qwen3-vl:2b
ollama pull qwen2.5:7b
ollama list
.\.venv\Scripts\Activate.ps1
python main.py --help
```

若 PowerShell 禁止激活脚本，跳过激活，将下面命令中的 `python` 换成 `.\.venv\Scripts\python.exe`。macOS 和 Linux 可用 `python3.11 -m venv .venv` 和 `source .venv/bin/activate`，再安装依赖并拉取模型。首次下载需要联网。实验使用本地权重，推理请求发往 `127.0.0.1:11434`。

## 使用方法

准备一个存放 PDF 副本的目录 `data/papers`，另将照片放入 `data/images`。也可直接将参数替换成已有目录的绝对路径，含空格的路径加双引号。程序递归扫描，跳过项目的 .local、.git、.venv 等嵌套工作目录。可以直接指定 .local 中的子目录。

### 建库与检索

```powershell
python main.py index_papers data/papers
python main.py search_paper "目标未知时如何判断支持、反对或中立并给出依据" -k 2
python main.py search_paper "重排搜索结果" --files-only
python main.py index_images data/images
python main.py search_image "草地上的斑马" -k 3
python main.py search_image "餐盒里的水果和蔬菜" --files-only
```

默认返回前 5 个文件。加 `--files-only` 只输出绝对路径。分值是归一化向量的点积，越高表示越相似，不能解释为概率。支持 JPG、JPEG、PNG、WebP 和 BMP。文件新增或修改后重新执行对应的 index 命令，已有索引会跳过大小、修改时间和模型配置未变的文件。检索跳过失效路径。

### 单篇与批量归档

**省略 --dry-run 会移动文件。** 批量命令覆盖指定目录及已有子目录中的 PDF，请先在副本上预览。下列单篇示例假设目录中有 2025.ccl-1.23.pdf。

```powershell
$topics = "社交网络与立场检测,搜索与信息检索,智能体协作与模型记忆,推荐系统,计算机视觉,多视图聚类"
python main.py add_paper "data/papers/2025.ccl-1.23.pdf" --topics $topics --dry-run
python main.py add_paper "data/papers/2025.ccl-1.23.pdf" --topics $topics
python main.py organize_papers data/papers --topics $topics --dry-run
python main.py organize_papers data/papers --topics $topics
python main.py index_papers data/papers
```

单篇命令在文件所在目录创建主题子目录。如果所在目录名已属于给定主题，则将其视作分类目录，避免重复嵌套，改分类时移到同级主题目录。批量命令统一归入指定根目录的主题子目录。目标重名会追加编号，已在目标目录的文件保持原位。归档会更新已索引路径，首次加入的文件需执行 index_papers 才能搜索。分类必须从给定主题中选择一项，可加入“其他”接收边界案例。

## 技术设计

| 模块 | 实现 |
| --- | --- |
| PDF 处理 | PyMuPDF 按物理页提取，最多 1550 字符一段，相邻段重叠 150 字符。整份无文字层时用视觉模型逐页转写，结果标记为【视觉转写】。 |
| 语义检索 | qwen3-embedding:0.6b 批量编码。SQLite 保存路径、页码、正文、文件状态和向量。NumPy 计算余弦相似度，每篇保留最高分段。 |
| 图片检索 | Pillow 缩放图片，qwen3-vl:2b 生成中文描述，再嵌入描述并与文本查询匹配。检索时无需重新读取图片像素。 |
| 自动分类 | 从标题和摘要提取信息，qwen3-embedding:0.6b 排序，qwen2.5:7b 按 JSON Schema 从候选中选择。程序校验主题和目标目录。 |

`main.py` 管理命令和文件移动，`engine.py` 封装推理、抽取和索引。可用环境变量 EMBED_MODEL、VISION_MODEL、CHAT_MODEL 选择本机兼容模型。更换模型后建议重建索引。索引位于 `.local/index.sqlite`，含本机路径和原文，避免公开。若要清空库，关闭进程后将该文件移出项目备份，再重新建库。向量检索为线性扫描，适合个人规模的资料库。

### 分类提示词的设计依据

1. **提取文献内容。** [classification.py](classification.py) 根据首页上部的字号估计标题，在前三页查找 Abstract 或摘要标记。找不到时取正文开头，无文字时利用视觉转写。版式复杂的论文可能误提标题或摘要。
2. **按主题相似度排序。** 参考 [ICXML 的候选提取与重排设计](https://aclanthology.org/2024.findings-naacl.134/)，这里用本地嵌入模型检索主题。常见标签使用中英文范围说明，未知标签直接使用名称。最多提供前 12 个候选，超过 12 类时正确类别可能被提前过滤。9–12 个候选时仅传名称给大模型。可在 DEFINITIONS 中补充自定义主题说明。
3. **根据证据做单选。** 借鉴 [CARP 提示词中的文本线索提取](https://aclanthology.org/2023.findings-emnlp.603/)，要求模型返回证据短语、研究任务和主题。程序校验主题，允许模型选择向量排名较低的类别。证据短语没有自动核对，仅供分类过程使用。对于用户与物品冷启动同时出现的主题组合，补充说明如何区分缺少历史的一方。

以上为针对本地单标签归档的改写，未训练分类器或使用论文中的标注示例。当前分类需要同时安装嵌入模型与对话模型。

## 实验演示报告

使用 16 份本地 PDF 副本（含 3 页手写笔记）和作业指定的 [COCO128 压缩包](https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip)。解压后将 `coco128/images/train2017` 作为图片目录，未使用标签训练模型。提交包包含源码、文档、测试清单和评测结果，不含 PDF 和原始图片库。下图由本次命令输出排版后在浏览器中截取，搜图结果附对应文件缩略图。

### 1. 单篇与批量分类

单篇先归档 1 份，再递归处理全部 16 份，移动其余 15 份。归档后逐字节比对，所有副本均与原件一致。六类依次为推荐系统 6 份、社交网络与立场检测 5 份、智能体协作与模型记忆 2 份、搜索与信息检索 1 份、计算机视觉 1 份、多视图聚类 1 份。

![分类命令和归档路径](docs/archive.png)

初次使用“大语言模型与智能体”这一宽泛类别时，模型把搜索重排和序列推荐论文也分到该类。细化主题并要求模型先概括研究任务后，两篇分别归入检索和推荐。没有人工标注的全量真值，处理成功数只反映程序执行情况。

### 2. 论文检索

16 份文件共得到 766 个片段。查询目标未知时的立场判断，第一条命中 2025.ccl-1.23.pdf 第 3 页，包含识别目标、生成观点和判断立场的任务定义。另用文件列表模式搜索“重排搜索结果”，首条为 2023.emnlp-main.923.pdf。

![页码和原文片段](docs/paper.png)

### 3. 图片检索

128 张图片全部入库。“草地上的斑马”的前两名均为斑马，第三名为草地上的马术场景。描述向量能匹配环境相似的图像，也可能混淆近似主体。

![图片描述与检索结果](docs/image.png)

### 4. 验证与限制

```powershell
python -m unittest -v
```

10 项离线测试覆盖标题与摘要提取、无摘要回退、候选排序和模型输出校验，以及主题校验、递归扫描、重名保护与预览、增量索引和移动后检索。手写笔记三页均返回转写，但个别术语、公式和字母识别有误。检索后应核对原页。混合型 PDF 中单独的扫描页不会触发整篇视觉转写。模型描述可能遗漏细节，短查询仍会返回最接近的结果，即使库中没有完全匹配的资料。

### 5. 附录 50 篇论文的独立评测

全部 50 篇 PDF 均可解析，合计 1672 页、4699 个片段。每篇预先拟定一个中文问题，检索范围固定为这 50 篇，未混入个人论文。

| 指标 | 本机实测 |
|---|---:|
| 分类与参考分组一致 | 43/50（86%） |
| 目标论文排在第 1 位 | 45/50（90%） |
| 目标论文进入前 3 位 | 48/50（96%） |

![附录论文运行汇总](docs/benchmark.png)

与[初版 30/50](docs/baseline.md)相比，新版有 14 篇从分歧变为一致，1 篇反向变化。仅按向量取第一名也达到 43/50，两种方法有 7 篇选择不同。自然语言处理由 2/10 升至 9/10，具身智能由 1/6 升至 3/6。附录没有逐篇标准标签，参考分组由列表次序推定。新版基于已观察到的分歧设计，在同一批资料上复测，尚不能推断新数据上的准确率。

对原有 16 份个人文献和 11 份冷启动文献执行预览，最终分类均与现有目录一致。冷启动主题说明参考了前期的错分案例。该检查用于验证原有归档是否改变，未使用个人论文作为独立标准答案。上文个人文献截图保留的是初次运行记录。

查看[评测报告和混淆矩阵](docs/benchmark.md)、[查询与参考分组](docs/cases.csv)、[逐篇结果](docs/results.csv)、[方法对照表](docs/comparison.csv)。重新评测可能改变预测目录与结果表，历史截图和报告不会自动更新。

#### 复现

安装前文依赖并启动 Ollama 后运行以下命令。首次下载需要联网和约 600 MB 的 PDF 存储空间，另需索引空间。下载中断后可再次运行。

```powershell
python benchmark.py --download
python compare.py
```

已有文件时可直接运行 `python benchmark.py`。脚本按 arXiv 编号查找 `.local/official` 下的 PDF，在该目录按预测主题移动文件，并在 `.local/benchmark/index.sqlite` 建立独立索引。请勿把个人文件放入这个测试目录。也可手动将每篇保存为 `编号.pdf` 后离线运行。compare.py 核对题目与参考分组，重新计算向量首选，并把初版 baseline.csv 和最新 results.csv 对齐到 comparison.csv。常规 main.py 仍使用个人库。