# Photo-Watermark-2-For-SEHW

大语言模型辅助软件工程(2025)作业Photo Watermark 2

## 项目简介

这是一个基于 Python 和 PySide6 开发的 Windows 桌面水印工具，支持为图片批量添加文本或图片水印。

## 功能特性

### 1. 文件处理
- ✅ 支持单张或批量导入图片（拖拽或文件选择器）
- ✅ 支持导入整个文件夹
- ✅ 显示已导入图片的列表和缩略图
- ✅ 支持格式：JPEG, PNG, BMP, TIFF（PNG支持透明通道）
- ✅ 输出格式：JPEG 或 PNG
- ✅ 防止覆盖原图（禁止导出到原文件夹）
- ✅ 自定义文件命名规则（前缀/后缀）
- ✅ JPEG 质量调节（0-100）
- ✅ 图片尺寸调整功能

### 2. 水印类型
- ✅ **文本水印**
  - 自定义文本内容
  - 微软雅黑字体
  - 可调节字号
  - 调色板选择字体颜色
  - 可调节透明度（0-100%）
  
- ✅ **图片水印**
  - 从本地选择图片作为水印
  - 支持透明通道的 PNG 图片
  - 按比例或自由调整大小
  - 可调节透明度（0-100%）

### 3. 水印布局与样式
- ✅ **实时预览**：所有调整实时显示在预览窗口
- ✅ **位置设置**
  - 九宫格预设位置（四角、四边中点、正中心）
  - **手动拖拽**：直接在预览图上拖拽水印到任意位置
- ✅ **旋转**：滑块调节任意角度旋转水印

### 4. 配置管理
- ✅ **水印模板**
  - 保存当前水印设置为模板
  - 加载、管理和删除已保存的模板
  - 程序启动时自动加载上次设置

## 技术栈

- **Python 3.8+**
- **PySide6** - GUI框架
- **Pillow** - 图像处理
- **pyinstaller** - 打包工具
- **click** - 命令行工具（预留）
- **piexif** - EXIF信息处理
- **tkinterdnd2** - 拖拽支持（预留）

## 安装与运行

### 从源码运行

1. 克隆仓库
```bash
git clone https://github.com/yourusername/Photo-Watermark-2-For-SEHW.git
cd Photo-Watermark-2-For-SEHW
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 运行程序
```bash
python main.py
```

### 打包为 EXE

1. 安装依赖
```bash
pip install -r requirements.txt
```

2. 运行打包脚本
```bash
python build.py
```

3. 在 `dist` 文件夹中找到生成的 `照片水印工具.exe`

## 使用说明

### 基本流程

1. **导入图片**
   - 点击"添加文件"选择单张或多张图片
   - 点击"添加文件夹"导入整个文件夹的图片
   
2. **设置水印**
   - 选择水印类型（文本或图片）
   - 配置水印参数（内容、颜色、大小、透明度等）
   - 在预览窗口中实时查看效果
   
3. **调整位置**
   - 使用九宫格按钮快速定位
   - 或者直接在预览窗口中拖拽水印到想要的位置
   
4. **导出图片**
   - 设置输出格式和文件命名规则
   - 点击"导出所有图片"
   - 选择输出文件夹（不能选择原图所在文件夹）

### 高级功能

- **保存模板**：将当前设置保存为模板，方便下次使用
- **旋转水印**：使用旋转滑块调整水印角度
- **透明度调节**：调整水印的透明度，适应不同背景

## 项目结构

```
Photo-Watermark-2-For-SEHW/
├── main.py                 # 主程序入口
├── build.py               # 打包脚本
├── requirements.txt       # 依赖列表
├── .gitignore            # Git忽略文件
├── README.md             # 项目说明
├── target.txt            # 需求文档
├── core/                 # 核心功能模块
│   ├── __init__.py
│   ├── watermark.py      # 水印处理
│   ├── image_processor.py # 图片处理
│   └── config.py         # 配置管理
├── ui/                   # UI模块
│   ├── __init__.py
│   ├── main_window.py    # 主窗口
│   └── preview_widget.py # 预览控件
└── config/               # 配置文件夹（自动生成）
    ├── settings.json
    ├── last_config.json
    └── templates/        # 模板文件夹
```

## Git 提交规范

本项目遵循[约定式提交](https://www.conventionalcommits.org/zh-hans/)规范：

```
<类型>[可选的作用域]: <描述>

[可选的正文]

[可选的脚注]
```

### 常用类型
- `feat`: 新功能
- `fix`: 修复bug
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建过程或辅助工具的变动

### 示例
```bash
git commit -m "feat: 实现文本水印功能"
git commit -m "fix: 修复图片导出时的透明度问题"
git commit -m "docs: 更新README使用说明"
```

## 开发说明

### 核心实现

1. **水印处理**（`core/watermark.py`）
   - 图片水印通过 PIL 的 alpha_composite 实现
   - 文本水印先转换为图片，再调用图片水印函数
   
2. **拖拽功能**（`ui/preview_widget.py`）
   - 自定义 QLabel 控件
   - 监听鼠标事件实现拖拽
   - 实时计算水印位置并更新预览

3. **配置管理**（`core/config.py`）
   - JSON 格式存储配置和模板
   - 支持自动保存最后使用的设置

## 系统要求

- Windows 10 或更高版本
- Python 3.8 或更高版本（运行源码）
- 4GB RAM
- 500MB 可用磁盘空间

## 许可证

MIT License

## 作者

SEHW 课程作业项目

## 更新日志

### v1.0.0 (2025-09-30)
- ✅ 实现所有核心功能
- ✅ 支持文本和图片水印
- ✅ 实现手动拖拽功能
- ✅ 完成配置管理和模板系统
- ✅ 支持打包为 Windows EXE
