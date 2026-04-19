/**
 * 电商详情图生成器 - 前端逻辑
 */

// 国际化文本
const i18n = {
    zh: {
        title: '商品详情图生成器',
        uploadHint: '拖拽图片到此处或点击上传',
        uploadSub: '支持 JPG, PNG, WebP 格式',
        productDesc: '产品描述',
        productDescPlaceholder: '例如：女士夏季连衣裙，V领设计，飘逸感',
        material: '材质',
        materialPlaceholder: '例如：100%纯棉、真丝、聚酯纤维',
        style: '风格',
        stylePlaceholder: '例如：简约现代、复古优雅、运动休闲',
        imageCount: '生成数量',
        generate: '生成详情图',
        generatedImages: '生成结果',
        downloadAll: '全部下载',
        resultPlaceholder: '上传图片并填写描述后点击生成',
        settings: 'API 设置',
        apiBaseUrl: 'API Base URL',
        apiBaseUrlHint: '例如：https://api.openai.com/v1 或 https://api.siliconflow.cn/v1',
        apiKey: 'API Key',
        apiKeyHint: '您的 API 密钥将保存在本地浏览器中',
        visionModel: '视觉模型',
        visionModelHint: '用于分析图片并生成 prompt，如：gpt-4o、qwen-vl-plus',
        imageModel: '图像生成模型',
        imageModelHint: '用于生成详情图，如：dall-e-3、stable-diffusion-xl',
        imageSize: '图片尺寸',
        imageQuality: '图片质量',
        standard: '标准',
        hd: '高清',
        reset: '重置',
        save: '保存设置',
        download: '下载图片',
        generating: '正在生成图片...',
        generatingTip: '这可能需要 30-60 秒',
        configRequired: '请先配置 API 设置',
        inputRequired: '请填写产品描述',
        saved: '设置已保存',
        downloadSuccess: '下载成功',
        generateError: '生成失败，请检查 API 配置',
    },
    en: {
        title: 'Product Image Generator',
        uploadHint: 'Drag image here or click to upload',
        uploadSub: 'Support JPG, PNG, WebP formats',
        productDesc: 'Product Description',
        productDescPlaceholder: 'e.g.: Women\'s summer dress, V-neck design, flowy',
        material: 'Material',
        materialPlaceholder: 'e.g.: 100% cotton, silk, polyester',
        style: 'Style',
        stylePlaceholder: 'e.g.: minimalist modern, vintage elegant, casual sporty',
        imageCount: 'Image Count',
        generate: 'Generate Detail Images',
        generatedImages: 'Generated Images',
        downloadAll: 'Download All',
        resultPlaceholder: 'Upload image and fill in description to generate',
        settings: 'API Settings',
        apiBaseUrl: 'API Base URL',
        apiBaseUrlHint: 'e.g.: https://api.openai.com/v1 or https://api.siliconflow.cn/v1',
        apiKey: 'API Key',
        apiKeyHint: 'Your API key will be saved locally in browser',
        visionModel: 'Vision Model',
        visionModelHint: 'Analyzes image and generates prompts, e.g.: gpt-4o, qwen-vl-plus',
        imageModel: 'Image Generation Model',
        imageModelHint: 'Generates detail images, e.g.: dall-e-3, stable-diffusion-xl',
        imageSize: 'Image Size',
        imageQuality: 'Image Quality',
        standard: 'Standard',
        hd: 'HD',
        reset: 'Reset',
        save: 'Save Settings',
        download: 'Download Image',
        generating: 'Generating images...',
        generatingTip: 'This may take 30-60 seconds',
        configRequired: 'Please configure API settings first',
        inputRequired: 'Please fill in product description',
        saved: 'Settings saved',
        downloadSuccess: 'Download successful',
        generateError: 'Generation failed, please check API configuration',
    }
};

// 当前语言
let currentLang = 'zh';

// 当前选中的图片数量
let selectedCount = 4;

// 上传的图片文件
let uploadedFile = null;

// 生成的图片数据
let generatedImages = [];

// API 配置
let apiConfig = {
    apiBaseUrl: '',
    apiKey: '',
    visionModel: 'gpt-4o',
    imageModel: 'dall-e-3',
    imageSize: '1024x1024',
    imageQuality: 'standard'
};

// DOM 元素
const elements = {
    langToggle: document.getElementById('langToggle'),
    langText: document.getElementById('langText'),
    settingsBtn: document.getElementById('settingsBtn'),
    settingsModal: document.getElementById('settingsModal'),
    closeSettings: document.getElementById('closeSettings'),
    resetSettings: document.getElementById('resetSettings'),
    saveSettings: document.getElementById('saveSettings'),
    uploadArea: document.getElementById('uploadArea'),
    uploadPlaceholder: document.getElementById('uploadPlaceholder'),
    previewImage: document.getElementById('previewImage'),
    clearImage: document.getElementById('clearImage'),
    fileInput: document.getElementById('fileInput'),
    description: document.getElementById('description'),
    material: document.getElementById('material'),
    style: document.getElementById('style'),
    generateBtn: document.getElementById('generateBtn'),
    resultGrid: document.getElementById('resultGrid'),
    downloadAllBtn: document.getElementById('downloadAllBtn'),
    loadingOverlay: document.getElementById('loadingOverlay'),
    toast: document.getElementById('toast'),
    toastMessage: document.getElementById('toastMessage'),
    imagePreviewModal: document.getElementById('imagePreviewModal'),
    closeImagePreview: document.getElementById('closeImagePreview'),
    previewModalImage: document.getElementById('previewModalImage'),
    downloadSingleBtn: document.getElementById('downloadSingleBtn'),
    previewTitle: document.getElementById('previewTitle'),
    // 设置表单
    apiBaseUrl: document.getElementById('apiBaseUrl'),
    apiKey: document.getElementById('apiKey'),
    visionModelName: document.getElementById('visionModelName'),
    imageModelName: document.getElementById('imageModelName'),
    imageSize: document.getElementById('imageSize'),
    imageQuality: document.getElementById('imageQuality'),
};

// 初始化
function init() {
    // 加载保存的配置
    loadConfig();

    // 应用语言
    applyLanguage();

    // 绑定事件
    bindEvents();

    // 更新数量选择器
    updateCountSelector();
}

// 加载配置
function loadConfig() {
    const savedConfig = localStorage.getItem('apiConfig');
    if (savedConfig) {
        apiConfig = { ...apiConfig, ...JSON.parse(savedConfig) };
        elements.apiBaseUrl.value = apiConfig.apiBaseUrl;
        elements.apiKey.value = apiConfig.apiKey;
        elements.visionModelName.value = apiConfig.visionModel;
        elements.imageModelName.value = apiConfig.imageModel;
        elements.imageSize.value = apiConfig.imageSize;
        elements.imageQuality.value = apiConfig.imageQuality;
    }

    const savedLang = localStorage.getItem('lang');
    if (savedLang) {
        currentLang = savedLang;
    }
}

// 应用语言
function applyLanguage() {
    const texts = i18n[currentLang];
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (texts[key]) {
            el.textContent = texts[key];
        }
    });

    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        if (texts[key]) {
            el.placeholder = texts[key];
        }
    });

    elements.langText.textContent = currentLang === 'zh' ? 'EN' : '中';
}

// 绑定事件
function bindEvents() {
    // 语言切换
    elements.langToggle.addEventListener('click', () => {
        currentLang = currentLang === 'zh' ? 'en' : 'zh';
        localStorage.setItem('lang', currentLang);
        applyLanguage();
    });

    // 设置弹窗
    elements.settingsBtn.addEventListener('click', openSettings);
    elements.closeSettings.addEventListener('click', closeSettings);
    document.querySelector('#settingsModal .modal-backdrop').addEventListener('click', closeSettings);
    elements.saveSettings.addEventListener('click', saveSettings);
    elements.resetSettings.addEventListener('click', resetSettings);

    // 图片上传
    elements.uploadArea.addEventListener('click', () => elements.fileInput.click());
    elements.fileInput.addEventListener('change', handleFileSelect);
    elements.uploadArea.addEventListener('dragover', handleDragOver);
    elements.uploadArea.addEventListener('dragleave', handleDragLeave);
    elements.uploadArea.addEventListener('drop', handleDrop);
    elements.clearImage.addEventListener('click', clearImage);

    // 数量选择
    document.querySelectorAll('.count-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            selectedCount = parseInt(btn.dataset.count);
            updateCountSelector();
        });
    });

    // 生成按钮
    elements.generateBtn.addEventListener('click', generateImages);

    // 图片预览弹窗
    elements.closeImagePreview.addEventListener('click', closeImagePreview);
    document.querySelector('#imagePreviewModal .modal-backdrop').addEventListener('click', closeImagePreview);

    // 全部下载
    elements.downloadAllBtn.addEventListener('click', downloadAll);
}

// 打开设置弹窗
function openSettings() {
    elements.settingsModal.classList.remove('hidden');
}

// 关闭设置弹窗
function closeSettings() {
    elements.settingsModal.classList.add('hidden');
}

// 保存设置
function saveSettings() {
    apiConfig = {
        apiBaseUrl: elements.apiBaseUrl.value,
        apiKey: elements.apiKey.value,
        visionModel: elements.visionModelName.value,
        imageModel: elements.imageModelName.value,
        imageSize: elements.imageSize.value,
        imageQuality: elements.imageQuality.value
    };
    localStorage.setItem('apiConfig', JSON.stringify(apiConfig));
    closeSettings();
    showToast(i18n[currentLang].saved, 'success');
}

// 重置设置
function resetSettings() {
    elements.apiBaseUrl.value = '';
    elements.apiKey.value = '';
    elements.visionModelName.value = 'gpt-4o';
    elements.imageModelName.value = 'dall-e-3';
    elements.imageSize.value = '1024x1024';
    elements.imageQuality.value = 'standard';
}

// 图片拖拽处理
function handleDragOver(e) {
    e.preventDefault();
    elements.uploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    elements.uploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    elements.uploadArea.classList.remove('dragover');
    const files = e.dataTransfer.files;
    if (files.length > 0 && files[0].type.startsWith('image/')) {
        handleImageFile(files[0]);
    }
}

function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        handleImageFile(files[0]);
    }
}

function handleImageFile(file) {
    uploadedFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
        elements.previewImage.src = e.target.result;
        elements.previewImage.classList.remove('hidden');
        elements.uploadPlaceholder.classList.add('hidden');
        elements.clearImage.classList.remove('hidden');
    };
    reader.readAsDataURL(file);
}

function clearImage(e) {
    e.stopPropagation();
    uploadedFile = null;
    elements.previewImage.src = '';
    elements.previewImage.classList.add('hidden');
    elements.uploadPlaceholder.classList.remove('hidden');
    elements.clearImage.classList.add('hidden');
    elements.fileInput.value = '';
}

// 更新数量选择器
function updateCountSelector() {
    document.querySelectorAll('.count-btn').forEach(btn => {
        btn.classList.toggle('active', parseInt(btn.dataset.count) === selectedCount);
    });
}

// 显示 Toast
function showToast(message, type = '') {
    elements.toastMessage.textContent = message;
    elements.toast.className = 'toast' + (type ? ` ${type}` : '');
    elements.toast.classList.remove('hidden');
    setTimeout(() => {
        elements.toast.classList.add('hidden');
    }, 3000);
}

// 显示/隐藏加载
function showLoading(show) {
    elements.loadingOverlay.classList.toggle('hidden', !show);
    elements.generateBtn.disabled = show;
}

// 生成图片
async function generateImages() {
    // 验证配置
    if (!apiConfig.apiKey) {
        showToast(i18n[currentLang].configRequired, 'error');
        openSettings();
        return;
    }

    // 验证输入
    const description = elements.description.value.trim();
    if (!description) {
        showToast(i18n[currentLang].inputRequired, 'error');
        return;
    }

    const material = elements.material.value.trim();
    const style = elements.style.value.trim();

    showLoading(true);

    try {
        // 构建 FormData
        const formData = new FormData();
        if (uploadedFile) {
            formData.append('image', uploadedFile);
        }
        formData.append('description', description);
        formData.append('material', material);
        formData.append('style', style);
        formData.append('language', currentLang);
        formData.append('count', selectedCount);
        formData.append('api_base_url', apiConfig.apiBaseUrl);
        formData.append('api_key', apiConfig.apiKey);
        formData.append('vision_model', apiConfig.visionModel);
        formData.append('image_model', apiConfig.imageModel);
        formData.append('image_size', apiConfig.imageSize);
        formData.append('image_quality', apiConfig.imageQuality);

        // 发送请求
        const endpoint = uploadedFile ? '/api/generate' : '/api/generate-text-only';
        const response = await fetch(endpoint, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const result = await response.json();

        if (result.success) {
            generatedImages = result.results;
            displayResults(result.results, result.original_image);
            elements.downloadAllBtn.classList.remove('hidden');
        } else {
            throw new Error(result.error || 'Generation failed');
        }
    } catch (error) {
        console.error('Generate error:', error);
        showToast(i18n[currentLang].generateError, 'error');
    } finally {
        showLoading(false);
    }
}

// 显示结果
function displayResults(results, originalImage) {
    elements.resultGrid.innerHTML = '';

    results.forEach((item, index) => {
        const card = document.createElement('div');
        card.className = 'result-card' + (item.error ? ' error' : '');

        if (item.error) {
            card.innerHTML = `
                <div class="result-card-error">
                    <strong>${item.name}</strong><br>
                    ${item.error}
                </div>
            `;
        } else {
            card.innerHTML = `
                <img class="result-card-image" src="data:image/png;base64,${item.image}" alt="${item.name}" data-index="${index}">
                <div class="result-card-content">
                    <div class="result-card-name">${item.name}</div>
                    <div class="result-card-actions">
                        <button class="result-card-btn view" data-index="${index}">
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
                                <circle cx="12" cy="12" r="3"/>
                            </svg>
                            ${currentLang === 'zh' ? '查看' : 'View'}
                        </button>
                        <button class="result-card-btn download" data-index="${index}">
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                                <polyline points="7 10 12 15 17 10"/>
                                <line x1="12" y1="15" x2="12" y2="3"/>
                            </svg>
                            ${currentLang === 'zh' ? '下载' : 'Download'}
                        </button>
                    </div>
                </div>
            `;
        }

        elements.resultGrid.appendChild(card);
    });

    // 绑定图片点击事件
    elements.resultGrid.querySelectorAll('.result-card-image').forEach(img => {
        img.addEventListener('click', () => openImagePreview(parseInt(img.dataset.index)));
    });

    elements.resultGrid.querySelectorAll('.result-card-btn.view').forEach(btn => {
        btn.addEventListener('click', () => openImagePreview(parseInt(btn.dataset.index)));
    });

    elements.resultGrid.querySelectorAll('.result-card-btn.download').forEach(btn => {
        btn.addEventListener('click', () => downloadImage(parseInt(btn.dataset.index)));
    });
}

// 打开图片预览
function openImagePreview(index) {
    const item = generatedImages[index];
    if (item && item.image) {
        elements.previewTitle.textContent = item.name;
        elements.previewModalImage.src = `data:image/png;base64,${item.image}`;
        elements.imagePreviewModal.classList.remove('hidden');
        elements.downloadSingleBtn.onclick = () => downloadImage(index);
    }
}

// 关闭图片预览
function closeImagePreview() {
    elements.imagePreviewModal.classList.add('hidden');
}

// 下载单张图片
function downloadImage(index) {
    const item = generatedImages[index];
    if (item && item.image) {
        const link = document.createElement('a');
        link.href = `data:image/png;base64,${item.image}`;
        link.download = `${item.name.replace(/\s+/g, '_')}_${Date.now()}.png`;
        link.click();
        showToast(i18n[currentLang].downloadSuccess, 'success');
    }
}

// 全部下载
function downloadAll() {
    generatedImages.forEach((item, index) => {
        if (item.image) {
            setTimeout(() => downloadImage(index), index * 500);
        }
    });
}

// 启动应用
init();