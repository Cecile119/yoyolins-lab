"""
API 配置文件
支持任何兼容 OpenAI 格式的图像生成 API
"""

# API 基础配置
API_BASE_URL = "https://api.openai.com/v1"  # 可替换为其他兼容 API
API_KEY = "your-api-key-here"  # 在此处填入你的 API Key

# 图像生成模型配置
IMAGE_MODEL = "dall-e-3"  # 模型名称，如: dall-e-3, stable-diffusion-xl 等

# 图像生成参数
IMAGE_SIZE = "1024x1024"  # 图像尺寸
IMAGE_QUALITY = "standard"  # 图像质量: standard, hd
IMAGE_COUNT = 4  # 每次生成的图片数量 (3-5)

# 详情图模板风格
DETAIL_TEMPLATES = [
    "product_showcase",      # 产品展示图
    "feature_highlight",     # 卖点突出图
    "lifestyle_scene",       # 场景生活图
    "size_specification",    # 规格尺寸图
    "material_closeup",      # 材质细节图
]