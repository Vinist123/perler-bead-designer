# 🧩 拼豆设计师 (Perler Bead Designer)

[![Skill Type](https://img.shields.io/badge/Type-AI%20Skill-blue)](https://github.com)
[![Python](https://img.shields.io/badge/Python-3.9%2B-green)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

一个 AI Skill，让你在任意支持 AI 编程助手的 IDE 中，**用自然语言对话就能把图片变成拼豆图纸**。

上传一张图片，对 AI 说「帮我生成拼豆图纸」，它会自动完成：图片像素化 → 颜色匹配到拼豆色板 → 生成带编号标注的可打印图纸。

> 支持 **7 种厂家色卡方案**（MARD / Coco / DMC / 卡卡 / 咪小窝 / 漫漫 / 盼盼），291–436 色可选。

---

## ✨ 特性

- **🗣️ 自然语言交互** — 不需要记命令，用日常对话就能生成图纸
- **🎨 7 厂色卡** — MARD、Coco、DMC、卡卡、咪小窝、漫漫、盼盼，一键切换
- **🏷️ 颜色编号标注** — 每颗豆子上直接标色号，对照图例一目了然
- **🖼️ 智能去背景** — 自动识别白色/浅色背景并留空，只保留主体
- **📦 材料清单** — 自动计算每种颜色所需豆数和购买包数
- **🎭 三种风格** — 3D 仿真圆珠 / 扁平圆点 / 方格子
- **📐 灵活尺寸** — 2×2 到 200×200，适配各种钉板

---

## 📥 安装

### 前置依赖

```bash
pip install Pillow
```

### WorkBuddy

在 WorkBuddy 对话中直接说：

```
帮我安装 skill：perler-bead-designer
```

或者手动安装：

```bash
git clone https://github.com/your-username/perler-bead-designer.git
cp -r perler-bead-designer ~/.workbuddy/skills/
```

重启 WorkBuddy 后即可使用。

---

### Claude Code (Anthropic)

将本项目的脚本注册为 Claude Code 的自定义 Slash Command：

```bash
# 1. 克隆仓库
git clone https://github.com/your-username/perler-bead-designer.git

# 2. 在你的项目根目录创建自定义命令
mkdir -p .claude/commands

# 3. 写入命令定义
cat > .claude/commands/perler-bead.md << 'EOF'
# 拼豆图纸生成

当用户要求"生成拼豆图纸"、"把图片做成拼豆"时执行：

## 流程

1. 向用户确认：
   - 色卡方案（MARD/Coco/DMC/卡卡/咪小窝/漫漫/盼盼，默认 MARD）
   - 网格大小（默认 29×29）
   - 是否去掉背景

2. 运行：
```
python3 <skill路径>/scripts/pixelate_image.py {图片} \
  --brand {色卡} --width {尺寸} --height {尺寸} \
  --exclude T01 --bg-ids {背景色号} \
  -o /tmp/pixel_data.json
```

3. 运行：
```
python3 <skill路径>/scripts/generate_pattern.py \
  /tmp/pixel_data.json --style pegboard \
  -o /tmp/perler_pattern.html
```

4. 将生成的 HTML 展示给用户。
EOF
```

安装后在对话中输入 `/perler-bead` 加图片即可使用。

---

### Cursor

在项目根目录创建 Cursor Rule（`.cursor/rules/perler-bead.mdc`）：

```md
---
description: 拼豆图纸生成，当用户要求把图片做成拼豆时自动触发
globs: **/*.{png,jpg,jpeg,webp,gif}
---

# 拼豆图纸生成规则

用户要求"生成拼豆图纸"、"把图片做成拼豆"、"设计拼豆图案"时：

1. 确认色卡方案（默认 MARD）和网格大小（默认 29×29）
2. 运行：
   python3 {skill目录}/scripts/pixelate_image.py {图片路径} \
     --brand MARD --width 29 --height 29 --exclude T01 --bg-ids H01 \
     -o /tmp/pixel_data.json
3. 运行：
   python3 {skill目录}/scripts/generate_pattern.py \
     /tmp/pixel_data.json --style pegboard \
     -o /tmp/perler_pattern.html
4. 告诉用户图纸生成完毕，文件路径为 /tmp/perler_pattern.html
```

配置完成后，在 Cursor 中打开图片并说「生成拼豆图纸」即可。

---

### Trae

在项目根目录创建工具配置：

```bash
mkdir -p .trae/tools
```

创建 `.trae/tools/perler-bead.json`：

```json
{
  "name": "拼豆图纸生成",
  "description": "将上传的图片转换为可打印的拼豆图纸",
  "trigger": ["生成拼豆图纸", "拼豆设计", "perler bead", "把图片做成拼豆"],
  "steps": [
    {
      "prompt": "用户上传了一张图片。请确认：1) 使用哪个厂家的色卡（MARD/Coco/DMC/卡卡/咪小窝/漫漫/盼盼，默认MARD）；2) 网格大小（默认29×29）；3) 是否去掉背景。然后运行 pixelate_image.py 和 generate_pattern.py 生成图纸。"
    }
  ]
}
```

---

### Qoder

```bash
mkdir -p .qoder/commands

cat > .qoder/commands/perler-bead.md << 'EOF'
---
name: 拼豆设计师
trigger:
  - "生成拼豆图纸"
  - "拼豆设计"
  - "perler bead"
  - "把图片做成拼豆"
---

当用户用以上关键词提问时：
1. 获取用户上传的图片
2. 向用户确认色卡和尺寸
3. 运行 scripts/pixelate_image.py 和 scripts/generate_pattern.py
4. 将生成的 HTML 图纸返回给用户
EOF
```

---

### 其他 AI IDE

本 Skill 的核心是两步 Python 脚本，只要 IDE 支持调用外部命令，就可以集成。将 `SKILL.md` 中的完整工作流程注册为 IDE 的自定义指令即可。

---

## 🗣️ 怎么用

安装好 Skill 后，直接用自然语言对 AI 说就可以了。以下是一些对话示例：

### 基础用法

> 👤 「帮我把这张图片生成拼豆图纸」

AI 会自动识别图片，使用默认参数（MARD 色卡、29×29）生成图纸。

---

### 指定厂家色卡

> 👤 「用卡卡色卡把这张图做成拼豆」
>
> 👤 「用 DMC 436 色生成拼豆图纸」
>
> 👤 「我手头是咪小窝的豆子，帮我生成这张图的图纸」

---

### 调整网格大小

> 👤 「生成 50×50 的拼豆图纸」
>
> 👤 「用大板子，58×58，帮我设计这张图」
>
> 👤 「29×29 太大了，缩小到 15×15」

---

### 去掉背景

> 👤 「这张图白色背景太多了，帮我去掉背景再生成图纸」
>
> 👤 「只保留角色本身，背景留空不要豆子」

AI 会自动匹配白色像素并留空，图纸上只显示主体图案。

---

### 切换视觉风格

> 👤 「用方格子风格生成图纸」
>
> 👤 「换成扁平圆点风格，看起来清爽一点」

---

### 组合使用

> 👤 「用 DMC 色卡，50×50，去掉白色背景，方格子风格，帮我生成这张图」

一次说完所有需求，AI 会自动处理。

---

## 📦 图纸里有什么

生成的 HTML 图纸包含三部分：

| 部分 | 内容 |
|------|------|
| **网格图案** | 每颗豆子用对应颜色渲染，并标注色号（如 `A22`、`F04`） |
| **颜色图例** | 按色系分组，列出每种种颜色名称+色号+实际用量 |
| **材料清单** | 推荐购买包数（按 1000 颗/包估算） |

图纸是单文件 HTML，可直接用浏览器打开、打印，或分享给朋友。

---

## 🎨 支持的色卡

| 厂家 | 色数 | 说明 |
|------|:----:|------|
| **MARD（码鞍）** | 291 | 默认，最常见，色域广 |
| **Coco** | 291 | 与 MARD 体系一致 |
| **DMC** | 436 | 颜色最多 |
| **卡卡** | 283 | 国产常见 |
| **咪小窝** | 291 | 国产常见 |
| **漫漫** | 289 | 国产常见 |
| **盼盼** | 291 | 国产常见 |

> 色卡数据来源：[XBRGB-Pindou](https://github.com/XBRGB-Pindou)

---

## 📁 项目结构

```
perler-bead-designer/
├── README.md                     # 本文件
├── SKILL.md                      # AI Skill 定义（大模型自动读取）
├── scripts/
│   ├── pixelate_image.py         # 图片像素化引擎
│   └── generate_pattern.py       # HTML 图纸渲染器
└── references/
    ├── bead_colors.md            # 色卡说明
    └── colors/                   # 7 厂官方色卡 JSON
```

---

## 🛠️ 依赖

| 依赖 | 用途 |
|------|------|
| Python 3.9+ | 运行环境 |
| Pillow | 图像处理 |

---

## 📝 常见问题

**Q: 生成的图纸颜色不准？**

换用其他厂家的色卡试试，比如 DMC 有 436 色，匹配空间更大。

**Q: 细节丢失太多？**

增大网格尺寸。对 AI 说「用 50×50 生成」即可。

**Q: 怎么知道每种豆子要买多少？**

图纸里的材料清单已经算好了，打开 HTML 就能看到。

**Q: 能加新厂家吗？**

可以。把色卡 JSON（格式同 `references/colors/` 里的文件）放入该目录即可，文件名即为品牌名。

---

## 🤝 贡献

欢迎 PR！主要方向：

- 新增厂家色卡数据
- 改进颜色匹配算法
- 更多输出格式（PDF、PNG）
- 优化交互体验

## 📄 许可

MIT
