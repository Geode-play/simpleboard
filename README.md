<p align="center">
  <img src="./assets/icon.png" alt="Simpleboard" width="88" />
</p>

<h1 align="center">Simpleboard</h1>

<p align="center">
  <b>给信息做减法，给思考留空间。</b><br />
  中文 &nbsp;|&nbsp; <a href="./README.en.md">English</a>
</p>

一个把知识内容转化为清晰、**100% 可编辑** Excalidraw 手写白板的 Agent Skill。先理清讲解逻辑与颜色语义，再用文字、公式、图示与留白组织成单页或多页原生矢量画布——每个文字、公式和箭头都可随时拖拽修改，**支持在 Obsidian / 网页版边讲边画**，并**支持导出标准 `.pptx` / `.pdf` 与 2× 高清 PNG**。

---

## 两套视觉风格

两套手写风格都源于菲尔兹奖得主的公开数学演讲手稿。

- **深色粉笔板书（Dark Chalkboard）** — 源于 2022 年菲尔兹奖得主 **Maryna Viazovska** 在赫尔辛基国际数学家大会（ICM 2022）的获奖报告手稿。 [On Discrete Fourier Uniqueness Sets in Euclidean Space](https://www.youtube.com/watch?v=Uh2gqiEC6eM&t=26142s)
- **浅色手写讲义（Light Ink Notes）** — 源于 2026 年菲尔兹奖得主 **王虹（Hong Wang）** 在费城国际数学家大会（ICM 2026）的特邀报告手稿。 [Restricted Orthogonal Projections](https://www.youtube.com/watch?v=jAkrFOp2BtE)

<table>
  <tr>
    <td width="50%">
      <img src="./examples/images/showcase-dark-carousel.gif" alt="Maryna Viazovska 深色板书复刻稿轮播" />
      <p align="center"><sub><b>深色粉笔板书 · Maryna Viazovska 手稿复刻</b></sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/showcase-light-carousel.gif" alt="王虹浅色手写讲义复刻稿轮播" />
      <p align="center"><sub><b>浅色手写讲义 · 王虹手稿复刻</b></sub></p>
    </td>
  </tr>
</table>

---

## 思考是有形状的

好的讲解不需要被塞进精致的卡片模板。当推理本身有了清晰的走向、颜色与留白，**思考自然会显出它的形状**。Simpleboard 把这套「先理逻辑、再落笔画面」的方法提炼为 4 条克制的规则：

1. **颜色语义契约**：动笔前先绑定概念与颜色——同一对象从公式、图示到结论全程同色追踪，对立概念不撞色，概念色不拿去装饰无关标题。
2. **讲法原型切换（A1–A5）**：按每页的讲解动作在 5 种手稿原型间自然切换，拒绝把「大标题 + 图 + 总结框」机械盖章到每一页。
3. **关系可视化与留白**：只有当空间、比例、方向或轨迹能让读者更快看懂时才画图；去掉所有无信息功能的装饰框，把编辑权留给人。
4. **自动校验 + 目视闭环**：内置边界、对比度、线条穿字与公式规范校验器，生成后自动渲 2× 高清图自检修正后再交付。

---

## 适用场景

| 适合用 Simpleboard | 不适合用 Simpleboard |
|---|---|
| 数学 / 物理公式推导与解题讲义（支持真上下标、堆叠分式、积分 `∫`/`∮`、`ℏ`） | 营销宣传页、商业发布会视觉海报 |
| 英语语法、科普机制、概念对比与读书/课程笔记 | 纯装饰性情绪金句图、图文封面 |
| 技术架构、算法流程与需要**边讲边画、随时修改**的课堂/分享白板 | 高密度财务报表、复杂 BI 数据大屏 |

> **语言提示**：由于视觉语言源于英文学术手稿，原生 `Excalifont` 在**全英文与数理公式**下表现最为轻盈舒展；同时也为中文内置了合适字体与排版调优，支持自由切换手写风格。

---

## 怎么使用？

### 1. 安装 Skill（二选一）

**方式 A · 命令行安装（推荐）：**

```bash
# 使用 skills CLI（支持 Claude Code / Codex / Antigravity 等）
npx skills add https://github.com/Geode-play/simpleboard --skill simpleboard

# 或直接 clone 到对应技能目录
git clone https://github.com/Geode-play/simpleboard ~/.claude/skills/simpleboard   # Claude Code
git clone https://github.com/Geode-play/simpleboard ~/.agents/skills/simpleboard   # Codex / Antigravity / 通用 Agent Skills
```

**方式 B · 直接让你的 AI 帮你装：**

> “帮我安装 simpleboard：把 `https://github.com/Geode-play/simpleboard` 克隆到我的 skills 目录。”

### 2. 直接对话生成（4 种常见场景）

装好后直接和 AI 对话即可。可按需指定 **`深色 / 浅色`**、**`单页 / N 页`**、**`英文 / 中文`**、**`保存为 .excalidraw 或 Obsidian .excalidraw.md`**（不指定时由 AI 按内容自动选择）：

| 你手头的材料 | 直接这样对 AI 说（可复制） | 会得到什么 |
|---|---|---|
| **一个主题** | `用 simpleboard 深色黑板，画一页全英板书讲清 Quantum Tunneling。` | 单页自由画布（无多余外框），结构清晰 |
| **一段笔记 / 文章** | `用 simpleboard 浅色讲义，把下面笔记拆成 3 页 16:9 讲义（存为 .excalidraw.md）：[粘贴文字]` | 3 页连贯多帧讲义（仅首页立主题，后续页自然衔接） |
| **一道数理题** | `用 simpleboard 浅色讲义做 2 页：第 1 页讲柯西不等式几何直觉，第 2 页带一道最值例题。` | 真堆叠分式、同色步骤追踪与等号验算 |
| **已有画布微调** | `在当前画布上把第 2 页的推导再拆细一点，保留我刚才改过的标注。` | 原位修改当前画布，不覆写你的手绘编辑 |

> **内容复核提示**：Skill 会自动校验排版、对比度与线条穿字，但**知识内容本身仍由 AI 生成**——涉及公式推导、事实或专业概念时，正式使用前建议快速复核一遍；得益于画布 **100% 可编辑**，发现任何偏差都可以直接在白板上修改。

### 3. 打开、编辑、放映与导出

- **Obsidian（推荐演示流）**：安装 **Excalidraw** 插件（加装内置商店的 **Slideshow** 脚本即可全屏翻页与**边讲边画**）；让 AI 保存为 `.excalidraw.md` 可零提示打开，也能在插件设置里挂载自己喜欢的本地手写字体。
- **网页版（零安装）**：直接把 `.excalidraw` 拖进 [excalidraw.com](https://excalidraw.com) 随时改字、拖图、加批注。
- **导出 `.pptx` / `.pdf` / 高清 PNG**：**直接对 AI 下指令即可**，例如 *「把这份画布导出成 PPTX 和 PDF」* 或 *「用开源行书龙藏体帮我导出高清图」*（也支持指定本机任意 `.ttf` / `.otf` 手写字体；导出需本机已安装 Chrome / Edge）。
  首次导出时可能会联网下载字体。PPTX 每页是一张图片，文字、公式和图形可在 Excalidraw 源画布中继续编辑。

---

## 效果示例

### 1. 全英单页（4 个不同领域 · 深浅双风格）

<table>
  <tr>
    <td width="50%">
      <img src="./examples/images/10-quantum-tunneling-dark.png" alt="Quantum Tunneling — Dark Chalkboard" />
      <p align="center"><sub><b>物理 · Quantum Tunneling</b>（深色）· 薛定谔方程、势垒衰减波与透射率</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/11-crispr-cas9-light.png" alt="How CRISPR-Cas9 Edits DNA — Light Ink" />
      <p align="center"><sub><b>分子生物 · How CRISPR-Cas9 Edits DNA</b>（浅色）· 双螺旋、Cas9 包络与双路径修复</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="./examples/images/12-prisoners-dilemma-light.png" alt="The Prisoner's Dilemma — Light Ink" />
      <p align="center"><sub><b>经济 / 博弈论 · The Prisoner's Dilemma</b>（浅色）· 2×2 双色收益矩阵与占优箭头</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/08-neural-network-dark.png" alt="How Neural Networks Learn — Dark Chalkboard" />
      <p align="center"><sub><b>人工智能 · How Neural Networks Learn</b>（深色）· 前向预测、损失函数、反向传播与梯度更新</sub></p>
    </td>
  </tr>
</table>

### 2. 多页连续讲义（3 页全英）

仅第 1 页立主题，第 2、3 页直接以蓝色追问起笔，延续同一套颜色与图元语义推进（`Snapshots → Branch & Merge → Merge vs. Rebase`）：

<table>
  <tr>
    <td width="33.3%">
      <img src="./examples/images/deck-git-p1.png" alt="How Git Actually Works — Slide 1" />
      <p align="center"><sub><b>1/3</b> · 不可变快照与指针</sub></p>
    </td>
    <td width="33.3%">
      <img src="./examples/images/deck-git-p2.png" alt="How Git Actually Works — Slide 2" />
      <p align="center"><sub><b>2/3</b> · 追问起笔：分支与合并</sub></p>
    </td>
    <td width="33.3%">
      <img src="./examples/images/deck-git-p3.png" alt="How Git Actually Works — Slide 3" />
      <p align="center"><sub><b>3/3</b> · Merge vs. Rebase 对比</sub></p>
    </td>
  </tr>
</table>

### 3. 推荐用法：数理讲义 & 英语笔记

<table>
  <tr>
    <td width="50%">
      <img src="./examples/images/deck-cs-p1.png" alt="Cauchy-Schwarz Slide 1" />
      <p align="center"><sub><b>数学讲义 · 柯西不等式 1/2</b> · 向量投影直觉与代数形式</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/deck-cs-p2.png" alt="Cauchy-Schwarz Slide 2" />
      <p align="center"><sub><b>数学讲义 · 柯西不等式 2/2</b> · 堆叠分数配凑与等号检验</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="./examples/images/01-english-prepositions-light.png" alt="英语介词 in/on/at" />
      <p align="center"><sub><b>英语笔记 · 介词 in / on / at</b> · 3D → 2D → 0D 空间直觉</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/02-english-articles-light.png" alt="英语冠词" />
      <p align="center"><sub><b>英语笔记 · 冠词镜头聚焦</b> · 泛指 / 锁定 / 抽象</sub></p>
    </td>
  </tr>
</table>

### 4. 中文排版调优 & 自定义手写字体

针对汉字方块字偏厚的特点，为中文加入了合适字体与排版调优（克制字号、宽松行距与短词行内高亮）。需要更换手写字体时，**直接要求 AI 即可**（例如让 AI 用开源行书「龙藏体」或你电脑里的手写字体导出），下方附默认字体与切换「龙藏体」的样本：

<table>
  <tr>
    <td width="50%">
      <img src="./examples/images/06-three-act-story-light.png" alt="三幕式故事曲线" />
      <p align="center"><sub><b>写作笔记 · 三幕式故事曲线</b>（浅色 · 默认小赖字体）</sub></p>
    </td>
    <td width="50%">
      <img src="./examples/images/13-euler-formula-cn-dark-longcang.png" alt="欧拉公式 — 龙藏体导出样本" />
      <p align="center"><sub><b>中文深色 · 欧拉公式</b>（自定义开源行书「龙藏体」导出样本）</sub></p>
    </td>
  </tr>
</table>

> 以上全部示例均为原创内容，对应的可编辑 `.excalidraw` 源文件及导出样本保存在 [`examples/`](./examples/) 目录中，下载后可直接拖入 Excalidraw 或 Obsidian 打开体验。

---

## License

代码与文档采用 [MIT License](./LICENSE)；`scripts/vendor/` 内的开源字体与 Rough.js 遵循各自协议，详见 [LICENSES.txt](./scripts/vendor/LICENSES.txt)。
