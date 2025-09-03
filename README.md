# 智能导演创意工坊后端服务

基于《故事风格DNA 5.0》方法论实现的智能内容创作后端API。

## 功能说明

### 主要功能
1. **文本解析** - 解析原始场景数据，提取"剧本基石"参数
2. **风格化抽样** - 基于创意摇奖机制生成导演风格参数
3. **智能权重调整** - 根据用户画像倾向动态调整参数权重

### API端点

#### 1. 健康检查
- **GET** `/api/health`
- 检查服务运行状态

#### 2. 文本解析 
- **POST** `/api/text-analysis`
- 输入：`{"input_text": "场景描述文本"}`
- 输出：剧本基石参数（核心主题、自动化等级、地域背景等）

#### 3. 风格化抽样
- **POST** `/api/style-sampling` 
- 输入：`{"scene_data": {...}}`（剧本基石数据）
- 输出：智能推荐的风格参数（写手家族、视角、口吻等）

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 启动服务
```bash
python app.py
```

服务将在 `http://localhost:5001` 启动

### 3. 测试API
```bash
# 健康检查
curl http://localhost:5001/api/health

# 文本解析测试
curl -X POST http://localhost:5001/api/text-analysis \
  -H "Content-Type: application/json" \
  -d '{"input_text": "当检测到有人回家时，自动开启客厅灯光"}'
```

## 技术架构

### 核心模块
- **StyleDNAEngine** - 风格DNA引擎，实现创意摇奖逻辑
- **权重调整器** - 基于用户画像动态调整参数权重
- **大模型集成** - 通过curl命令调用Gemini API

### 关键算法
1. **用户画像分析** - 基于场景特征计算画像倾向分布
2. **动态权重调整** - 根据画像和场景特点调整基础权重
3. **加权随机采样** - 实现"创意摇奖"机制

## 配置说明

### 大模型API配置
在 `app.py` 中修改 `GEMINI_API_CONFIG` 配置：
```python
GEMINI_API_CONFIG = {
    'url': 'http://ocean-dev.tuya-in.net/ocean/v1.0/proxy/ai',
    'headers': {
        'version': 'v2',
        'provider': 'GOOGLE', 
        'model-id': 'gemini-2.5-pro',
        'scene-id': '2f1aed3453cffe52',
        # ...
    }
}
```

### 基础权重配置
可在 `StyleDNAEngine.__init__()` 中调整各参数的基础权重，支持热更新扩展。

## 开发说明

这个后端服务专门为初中生用户设计，所有错误信息和日志都使用简洁易懂的中文，便于理解和调试。

核心设计思路是将复杂的AI创作流程拆解为清晰的步骤，让用户能够参与并控制整个创意过程。
