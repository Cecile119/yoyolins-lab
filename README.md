# 电商详情图生成器

面向跨境电商从业者的产品详情图生成工具。

## 功能特点

- 上传产品主图（可选）
- 输入产品描述、材质、风格
- 一键生成 3-5 张专业详情图
- 支持中英文双语界面
- 自定义 API 配置（支持 OpenAI DALL-E、硅基流动、通义万相等）

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API

编辑 `config.py` 或在网页设置中配置：

```python
API_BASE_URL = "https://api.siliconflow.cn/v1"  # 或其他兼容 API
API_KEY = "your-api-key-here"
IMAGE_MODEL = "stable-diffusion-xl"  # 或 dall-e-3
```

### 3. 启动服务

```bash
python server.py
```

### 4. 访问网页

打开浏览器访问：http://localhost:8000

## 支持的 API 服务

| 服务商 | API Base URL | 模型名称 |
|--------|--------------|----------|
| OpenAI | https://api.openai.com/v1 | dall-e-3 |
| 硅基流动 | https://api.siliconflow.cn/v1 | stable-diffusion-xl |
| 通义万相 | https://dashscope.aliyuncs.com/api/v1 | wanx-v1 |

## 生成的详情图类型

1. **产品展示图** - 白底专业摄影风格
2. **卖点突出图** - 渐变背景 + 文字标签
3. **场景生活图** - 自然生活方式展示
4. **规格尺寸图** - 技术规格标注
5. **材质细节图** - 材质纹理微距展示

## 目录结构

```
tts/
├── index.html          # 前端页面
├── static/
│   ├── style.css       # 样式文件
│   └── app.js          # 前端逻辑
├── server.py           # FastAPI 后端
├── config.py           # 配置文件
├── requirements.txt    # Python 依赖
└── README.md           # 说明文档
```