"""
电商产品详情图生成器 - FastAPI 后端服务
"""
import base64
import logging
import io
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx
import pdfplumber

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

import config

app = FastAPI(title="电商详情图生成器")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")


class APIConfig(BaseModel):
    api_base_url: str
    api_key: str
    vision_model: str = "gpt-4o"
    image_model: str = "dall-e-3"
    image_size: str = "1024x1024"
    image_quality: str = "standard"

    def base_url(self) -> str:
        return self.api_base_url.rstrip("/")


class GenerateRequest(BaseModel):
    description: str
    material: Optional[str] = ""
    style: Optional[str] = ""
    language: str = "zh"
    count: int = 4
    api_config: APIConfig


# 五种详情图的角色定义
DETAIL_ROLES = [
    {
        "name": "面料细节图",
        "name_en": "Fabric Closeup",
        "instruction": (
            "MACRO PHOTOGRAPHY ONLY. Extreme close-up shot, lens touching the fabric surface. "
            "Fill the entire frame with the textile weave, thread texture, and material grain. "
            "No full garment visible. Soft studio lighting to reveal surface texture. "
            "Shot type: macro, 1:1 ratio, depth of field showing fibers."
        )
    },
    {
        "name": "设计细节图",
        "name_en": "Design Detail",
        "instruction": (
            "FLAT LAY or MANNEQUIN shot focused on design construction. "
            "Show the garment laid flat on a clean surface OR on a headless mannequin. "
            "Highlight cut lines, seams, silhouette shape, collar/hem/waist design. "
            "Top-down or 45-degree angle. White or neutral background. "
            "Shot type: editorial product detail, full garment visible."
        )
    },
    {
        "name": "场景穿搭图",
        "name_en": "Lifestyle Scene",
        "instruction": (
            "LIFESTYLE PHOTOGRAPHY with a real person wearing the garment in an environment. "
            "Show the garment in motion or a natural pose — outdoors, café, urban street, or home interior. "
            "Natural ambient light, candid feel. The environment and mood matter as much as the product. "
            "Shot type: full-body or 3/4 body, environmental portrait."
        )
    },
    {
        "name": "工艺卖点图",
        "name_en": "Craft Highlight",
        "instruction": (
            "MEDIUM CLOSE-UP on a specific craftsmanship detail — stitching, buttons, zipper, pocket edge, hem finish, or print pattern. "
            "Single focused detail fills 60% of frame with soft background blur. "
            "Clean studio light. Shot type: product detail, shallow depth of field."
        )
    },
    {
        "name": "整体展示图",
        "name_en": "Full Product Showcase",
        "instruction": (
            "FULL PRODUCT studio shot on pure white background. "
            "Show the complete garment hanging or on a mannequin, front view. "
            "Professional even lighting, no shadows, true colors. "
            "Shot type: e-commerce hero image, full garment, white background."
        )
    },
]


async def analyze_image(
    image_base64: str,
    content_type: str,
    api_config: APIConfig,
) -> str:
    """
    第一步：只把图片发给视觉模型，让它描述产品的真实外观。
    返回产品外观的文字描述，不掺杂用户输入。
    """
    system_prompt = (
        "You are a product visual analyst. "
        "Describe ONLY what you actually see in the product image — "
        "shape, color, structure, materials visible, surface texture, notable features. "
        "Be precise and objective. Do NOT invent or assume anything not visible."
    )

    user_prompt = (
        "Describe this product's visual appearance in detail for use in image generation. "
        "Include: overall shape, colors, visible structural features, surface details. "
        "2-4 sentences, in English."
    )

    logger.info("=== 视觉模型请求 ===")
    logger.info("模型: %s", api_config.vision_model)
    logger.info("图片: content_type=%s, base64长度=%d", content_type, len(image_base64))
    logger.info("System prompt:\n%s", system_prompt)
    logger.info("User prompt:\n%s", user_prompt)

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{api_config.base_url()}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_config.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": api_config.vision_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{content_type};base64,{image_base64}"
                                },
                            },
                            {"type": "text", "text": user_prompt},
                        ],
                    },
                ],
                "max_tokens": 300,
            },
        )

    if response.status_code != 200:
        logger.error("视觉模型请求失败 %d: %s", response.status_code, response.text)
        raise HTTPException(
            status_code=response.status_code,
            detail=f"Vision API error: {response.text}",
        )

    visual_description = response.json()["choices"][0]["message"]["content"].strip()
    logger.info("=== 视觉模型回复（产品外观描述）===\n%s", visual_description)
    return visual_description


def build_prompts(
    visual_description: str,
    description: str,
    material: str,
    style: str,
    language: str,
    count: int,
) -> list[dict]:
    """
    第二步：把视觉模型的外观描述 + 用户填写的材质/风格，
    组合成发给图像生成模型的 prompt。
    """
    roles = DETAIL_ROLES[:count]
    prompts = []

    extra = ""
    if material:
        extra += f" Material: {material}."
    if style:
        extra += f" Style: {style}."
    if description:
        extra += f" Additional info: {description}."

    for r in roles:
        prompt = (
            f"{r['instruction']} "
            f"--- Product: {visual_description}{extra} --- "
            f"Do NOT change the shot type described above. Commercial photography, e-commerce quality."
        )
        name = r["name"] if language == "zh" else r["name_en"]
        prompts.append({"name": name, "prompt": prompt})

    return prompts


def _is_google_api(api_config: APIConfig) -> bool:
    return "generativelanguage.googleapis.com" in api_config.api_base_url


async def _generate_image_google(prompt: str, api_config: APIConfig, reference_image: str = None, content_type: str = "image/jpeg") -> str:
    """Google Gemini 原生 generateContent 接口，支持图生图"""

    parts = []
    if reference_image:
        parts.append({"inline_data": {"mime_type": content_type, "data": reference_image}})
    parts.append({"text": prompt})

    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "responseModalities": ["IMAGE", "TEXT"],
        },
    }

    # 从 base_url 里提取根域，拼原生 generateContent 地址
    # base_url 形如 https://generativelanguage.googleapis.com/v1beta/openai
    root = api_config.api_base_url.split("/openai")[0].rstrip("/")
    url = f"{root}/models/{api_config.image_model}:generateContent"

    logger.info("=== 图像生成请求（Google generateContent）===")
    logger.info("URL: %s", url)
    logger.info("模型: %s", api_config.image_model)
    logger.info("参考图: %s", "有" if reference_image else "无")
    logger.info("Prompt:\n%s", prompt)

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            url,
            params={"key": api_config.api_key},
            headers={"Content-Type": "application/json"},
            json=payload,
        )

    if response.status_code != 200:
        logger.error("图像生成请求失败 %d: %s", response.status_code, response.text)
        raise HTTPException(
            status_code=response.status_code,
            detail=f"Image API error: {response.text}",
        )

    body = response.json()
    logger.info("Google API 原始回包: %s", str(body)[:500])

    candidates = body.get("candidates", [])
    if not candidates:
        feedback = body.get("promptFeedback", {})
        raise HTTPException(status_code=502, detail=f"Google API 无候选结果，可能被安全过滤: {feedback}")

    parts_out = candidates[0].get("content", {}).get("parts", [])
    for part in parts_out:
        if "inlineData" in part:
            logger.info("图像生成成功")
            return part["inlineData"]["data"]

    raise HTTPException(status_code=502, detail=f"Google API 未返回图片数据，parts: {[list(p.keys()) for p in parts_out]}")


async def generate_image_with_api(prompt: str, api_config: APIConfig, reference_image: str = None, content_type: str = "image/jpeg") -> str:
    """根据 API 提供商选择对应的生图方式"""

    if _is_google_api(api_config):
        return await _generate_image_google(prompt, api_config, reference_image, content_type)

    # OpenAI 兼容接口（SiliconFlow、OpenAI 等）
    logger.info("=== 图像生成请求 ===")
    logger.info("模型: %s", api_config.image_model)
    logger.info("参考图: %s", "有" if reference_image else "无")
    logger.info("Prompt:\n%s", prompt)

    payload = {
        "model": api_config.image_model,
        "prompt": prompt,
        "n": 1,
        "size": api_config.image_size,
        "response_format": "b64_json",
    }

    if reference_image:
        payload["image"] = f"data:{content_type};base64,{reference_image}"

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{api_config.base_url()}/images/generations",
            headers={
                "Authorization": f"Bearer {api_config.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

        if response.status_code != 200:
            logger.error("图像生成请求失败 %d: %s", response.status_code, response.text)
            raise HTTPException(
                status_code=response.status_code,
                detail=f"Image API error: {response.text}",
            )
        logger.info("图像生成成功")

        item = response.json()["data"][0]

        if item.get("b64_json"):
            return item["b64_json"]
        elif item.get("url"):
            img_resp = await client.get(item["url"], timeout=60.0)
            if img_resp.status_code != 200:
                raise HTTPException(status_code=502, detail="Failed to download generated image")
            return base64.b64encode(img_resp.content).decode("utf-8")
        else:
            raise HTTPException(status_code=502, detail=f"Unexpected API response: {item}")


@app.get("/", response_class=HTMLResponse)
async def home():
    with open("home.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/image-gen", response_class=HTMLResponse)
async def image_gen():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/prompt", response_class=HTMLResponse)
async def prompt_page():
    with open("prompt.html", "r", encoding="utf-8") as f:
        return f.read()


@app.post("/api/generate")
async def generate_images(
    image: UploadFile = File(...),
    description: str = Form(...),
    material: str = Form(""),
    style: str = Form(""),
    language: str = Form("zh"),
    count: int = Form(4),
    api_base_url: str = Form(...),
    api_key: str = Form(...),
    vision_model: str = Form("gpt-4o"),
    image_model: str = Form("dall-e-3"),
    image_size: str = Form("1024x1024"),
    image_quality: str = Form("standard"),
):
    if not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="请上传图片文件")

    api_config = APIConfig(
        api_base_url=api_base_url,
        api_key=api_key,
        vision_model=vision_model,
        image_model=image_model,
        image_size=image_size,
        image_quality=image_quality,
    )

    image_data = await image.read()
    image_base64 = base64.b64encode(image_data).decode("utf-8")
    content_type = image.content_type or "image/jpeg"

    # 第一步：视觉模型只看图片，输出产品外观描述
    visual_description = await analyze_image(
        image_base64=image_base64,
        content_type=content_type,
        api_config=api_config,
    )

    # 第二步：外观描述 + 用户填写的材质/风格 → 组合成各详情图 prompt
    prompts = build_prompts(
        visual_description=visual_description,
        description=description,
        material=material,
        style=style,
        language=language,
        count=count,
    )

    # 第三步：图像生成，带入原图作为参考
    results = []
    for p in prompts:
        try:
            b64_image = await generate_image_with_api(
                prompt=p["prompt"],
                api_config=api_config,
                reference_image=image_base64,
                content_type=content_type,
            )
            results.append({
                "name": p["name"],
                "image": b64_image,
                "prompt": p["prompt"],
            })
        except Exception as e:
            results.append({
                "name": p["name"],
                "error": str(e),
                "prompt": p["prompt"],
            })

    return {
        "success": True,
        "original_image": image_base64,
        "results": results,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/api/generate-text-only")
async def generate_images_text_only(
    description: str = Form(...),
    material: str = Form(""),
    style: str = Form(""),
    language: str = Form("zh"),
    count: int = Form(4),
    api_base_url: str = Form(...),
    api_key: str = Form(...),
    vision_model: str = Form("gpt-4o"),
    image_model: str = Form("dall-e-3"),
    image_size: str = Form("1024x1024"),
    image_quality: str = Form("standard"),
):
    """无主图时，直接用文字描述生成（跳过视觉分析步骤）"""

    api_config = APIConfig(
        api_base_url=api_base_url,
        api_key=api_key,
        vision_model=vision_model,
        image_model=image_model,
        image_size=image_size,
        image_quality=image_quality,
    )

    base_info = description
    if material:
        base_info += f", material: {material}"
    if style:
        base_info += f", style: {style}"

    roles = DETAIL_ROLES[:count]
    prompts = [
        {
            "name": r["name"] if language == "zh" else r["name_en"],
            "prompt": f"{r['instruction']} Product: {base_info}. Commercial photography quality.",
        }
        for r in roles
    ]

    results = []
    for p in prompts:
        try:
            b64_image = await generate_image_with_api(p["prompt"], api_config)
            results.append({"name": p["name"], "image": b64_image, "prompt": p["prompt"]})
        except Exception as e:
            results.append({"name": p["name"], "error": str(e), "prompt": p["prompt"]})

    return {
        "success": True,
        "results": results,
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/config")
async def get_config():
    return {
        "api_base_url": config.API_BASE_URL,
        "image_model": config.IMAGE_MODEL,
        "image_size": config.IMAGE_SIZE,
        "image_quality": config.IMAGE_QUALITY,
        "image_count": config.IMAGE_COUNT,
    }


@app.get("/health")
async def health_check():
    return {"status": "ok"}


# ─────────────────────────────────────────────
#  Resume Generator
# ─────────────────────────────────────────────

@app.get("/resume", response_class=HTMLResponse)
async def resume_page():
    with open("resume.html", "r", encoding="utf-8") as f:
        return f.read()


RESUME_SYSTEM_PROMPT = """
You are a career data extractor. Given the text of a resume/CV, extract structured career information and return ONLY valid JSON (no markdown, no extra text).

The JSON must follow this exact schema:
{
  "name": "Full Name",
  "current_title": "Current or most recent job title",
  "summary": "2-3 sentence professional summary",
  "timeline": [
    {
      "id": 1,
      "period": "Jan 2020 – Mar 2023",
      "year_start": 2020,
      "company": "Company Name",
      "role": "Job Title",
      "location": "City, Country (or Remote)",
      "is_milestone": true,
      "milestone_label": "First leadership role",
      "description": "1-2 sentence description of key responsibilities",
      "achievements": ["Key achievement 1", "Key achievement 2"],
      "skills": ["Skill1", "Skill2", "Skill3"]
    }
  ],
  "education": [
    {
      "degree": "Degree Name",
      "school": "School Name",
      "year": "2018",
      "field": "Field of Study"
    }
  ],
  "core_skills": ["Skill1", "Skill2"],
  "languages": ["Chinese (Native)", "English (Fluent)"]
}

Rules:
- timeline must be ordered from OLDEST to NEWEST
- is_milestone: true only for significant career turning points (first job, promotion to leadership, company change with major scope increase, founding a company, etc.)
- milestone_label: a short phrase (3-6 words) describing why it's a milestone, only when is_milestone is true
- skills per role: 3-6 specific technical or functional skills used in that role
- core_skills: top 8-12 skills that define this person's professional identity across their whole career
- achievements: 1-3 bullet points per role, quantified if possible
- If information is missing, use null for that field
- Return ONLY the JSON object, no other text
"""


@app.post("/api/parse-resume")
async def parse_resume(
    pdf: UploadFile = File(...),
    api_base_url: str = Form(...),
    api_key: str = Form(...),
    model: str = Form("gpt-4o"),
):
    if not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="请上传 PDF 文件")

    pdf_data = await pdf.read()

    # Extract text from PDF
    try:
        with pdfplumber.open(io.BytesIO(pdf_data)) as doc:
            pages_text = []
            for page in doc.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)
        resume_text = "\n\n".join(pages_text)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"PDF 解析失败: {str(e)}")

    if not resume_text.strip():
        raise HTTPException(status_code=422, detail="PDF 中未能提取到文字内容，请确认 PDF 不是纯图片格式")

    logger.info("简历文字提取成功，共 %d 字符", len(resume_text))

    # Trim to avoid token overflow (~12k chars)
    if len(resume_text) > 12000:
        resume_text = resume_text[:12000]

    base_url = api_base_url.rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": RESUME_SYSTEM_PROMPT},
                        {"role": "user", "content": f"Resume text:\n\n{resume_text}"},
                    ],
                    "max_tokens": 3000,
                    "temperature": 0.2,
                },
            )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"API 请求失败: {str(e)}")

    if response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail=f"LLM API 错误: {response.text[:400]}",
        )

    import json
    raw = response.json()["choices"][0]["message"]["content"].strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error("JSON 解析失败: %s\nRaw: %s", e, raw[:500])
        raise HTTPException(status_code=502, detail="AI 返回的数据格式有误，请重试")

    logger.info("简历解析成功: %s", data.get("name", "Unknown"))
    return {"success": True, "data": data}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
