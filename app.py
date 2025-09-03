#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能导演创意工坊后端服务
基于故事风格DNA 5.0方法论实现风格化抽样
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import subprocess
import random
import logging
from typing import Dict, Any, List

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# CORS配置 - 支持生产环境
CORS(app, origins=[
    "http://localhost:8080",       # 本地开发
    "http://localhost:3000",       # 本地开发备用
    "https://scene.xingyan.me",    # 生产域名
    "https://*.vercel.app"         # Vercel预览环境
], supports_credentials=True)

# 大模型API配置
GEMINI_API_CONFIG = {
    'url': 'http://ocean-dev.tuya-in.net/ocean/v1.0/proxy/ai',
    'headers': {
        'version': 'v2',
        'provider': 'GOOGLE',
        'model-id': 'gemini-2.5-pro',
        'scene-id': '2f1aed3453cffe52',
        'stream': 'false',
        'Content-Type': 'application/json'
    }
}

class StyleDNAEngine:
    """故事风格DNA引擎 - 实现创意摇奖和权重调整逻辑"""
    
    def __init__(self):
        # 基础权重配置（可扩展）
        self.base_weights = {
            'structure_family': {
                'Storyteller': 10,   # 故事派
                'Analyst': 8,        # 分析派
                'Playbook': 8,       # 手册派
                'Documentary': 10,   # 纪实派
                'Humorist': 6,       # 幽默派
                'Poet': 5            # 诗意派
            },
            'perspective': {
                '第一人称': 8,
                '第二人称指导': 6,
                '第三人称': 7,
                '设备视角': 5,
                '旁观者/邻居视角': 4,
                '未来/回忆视角': 3
            },
            'tone': {
                '温暖/亲和': 9,
                '干练/专业': 7,
                '活泼/俏皮': 6,
                '纪实/客观': 7,
                '幽默/自嘲': 5,
                '悬疑/神秘': 4,
                '冷静/克制': 6
            },
            'rhetoric': {
                '对比': 6,
                '拟人': 8,
                '比喻': 7,
                '排比': 5,
                '设问': 6,
                '夸张': 4,
                '引用': 3
            },
            'emotion_curve': {
                '紧张→安心': 8,
                '凌乱→有序': 6,
                '疲惫→松弛': 5,
                '平淡→惊喜': 7,
                '好奇→解惑': 6,
                '混乱→掌控': 5
            }
        }
    
    def analyze_persona_bias(self, scene_data: Dict[str, Any]) -> Dict[str, float]:
        """
        分析用户画像倾向 - 基于场景数据生成画像权重分布
        """
        scores = {
            'beginner': 0,          # 入门者
            'lifestyle_seeker': 0,  # 生活品质追求者
            'tech_enthusiast': 0,   # 科技发烧友
            'family_guardian': 0,   # 家庭守护者
            'efficiency_maximizer': 0,  # 效率至上者
            'pet_lover': 0         # 宠物关爱家
        }
        
        # 根据核心主题评分
        core_theme = scene_data.get('coreTheme', '')
        if '安全' in core_theme:
            scores['family_guardian'] += 5
            scores['lifestyle_seeker'] += 2
        if '娱乐' in core_theme or '影音' in core_theme:
            scores['lifestyle_seeker'] += 5
            scores['tech_enthusiast'] += 2
        if '照明' in core_theme or '基础' in core_theme:
            scores['beginner'] += 4
        if '能源' in core_theme or '控制' in core_theme:
            scores['efficiency_maximizer'] += 4
            scores['tech_enthusiast'] += 3
        if '宠物' in core_theme:
            scores['pet_lover'] += 6
        if '舒适' in core_theme or '环境' in core_theme:
            scores['lifestyle_seeker'] += 4
        
        # 根据自动化等级评分
        automation_level = scene_data.get('automationLevel', '')
        if 'L1' in automation_level or '基础' in automation_level:
            scores['beginner'] += 3
            scores['lifestyle_seeker'] += 1
        elif 'L3' in automation_level or 'L4' in automation_level or '智能' in automation_level:
            scores['tech_enthusiast'] += 4
            scores['efficiency_maximizer'] += 2
        
        # 归一化为概率分布
        total_score = sum(scores.values()) or 1  # 避免除零
        probabilities = {k: v / total_score for k, v in scores.items()}
        
        # 找出主要画像
        main_persona = max(probabilities, key=probabilities.get)
        return {
            'distribution': probabilities,
            'main_persona': main_persona
        }
    
    def apply_weight_modifiers(self, base_weights: Dict[str, float], 
                             persona_bias: Dict[str, float], 
                             scene_data: Dict[str, Any]) -> Dict[str, float]:
        """
        应用动态权重调整器 - 只调整存在的键
        """
        adjusted_weights = base_weights.copy()
        main_persona = persona_bias.get('main_persona', '')
        distribution = persona_bias.get('distribution', {})
        
        # 基于主要画像调整权重（只调整存在的键）
        if main_persona == 'lifestyle_seeker':
            # 生活品质追求者偏爱故事感和诗意
            if 'Storyteller' in adjusted_weights:
                adjusted_weights['Storyteller'] *= (1 + 0.5 * distribution.get('lifestyle_seeker', 0))
            if 'Poet' in adjusted_weights:
                adjusted_weights['Poet'] *= (1 + 0.4 * distribution.get('lifestyle_seeker', 0))
        
        elif main_persona == 'tech_enthusiast':
            # 科技发烧友欣赏专业分析
            if 'Analyst' in adjusted_weights:
                adjusted_weights['Analyst'] *= (1 + 0.8 * distribution.get('tech_enthusiast', 0))
            if 'Documentary' in adjusted_weights:
                adjusted_weights['Documentary'] *= (1 + 0.3 * distribution.get('tech_enthusiast', 0))
        
        elif main_persona == 'beginner':
            # 入门者适合手册式教学
            if 'Playbook' in adjusted_weights:
                adjusted_weights['Playbook'] *= (1 + 0.6 * distribution.get('beginner', 0))
            if 'Storyteller' in adjusted_weights:
                adjusted_weights['Storyteller'] *= (1 + 0.3 * distribution.get('beginner', 0))
        
        elif main_persona == 'family_guardian':
            # 家庭守护者偏爱安全和温暖
            if 'Documentary' in adjusted_weights:
                adjusted_weights['Documentary'] *= 1.3
            if 'Storyteller' in adjusted_weights:
                adjusted_weights['Storyteller'] *= 1.2
        
        # 基于自动化等级调整（只调整存在的键）
        automation_level = scene_data.get('automationLevel', '')
        if 'L1' in automation_level or '基础' in automation_level:
            if 'Analyst' in adjusted_weights:
                adjusted_weights['Analyst'] *= 0.7  # 简单场景不适合复杂分析
            if 'Playbook' in adjusted_weights:
                adjusted_weights['Playbook'] *= 1.3  # 适合手册式教学
        elif 'L3' in automation_level or 'L4' in automation_level:
            if 'Analyst' in adjusted_weights:
                adjusted_weights['Analyst'] *= 1.4  # 复杂场景适合分析
            if 'Documentary' in adjusted_weights:
                adjusted_weights['Documentary'] *= 1.2
        
        return adjusted_weights
    
    def weighted_random_choice(self, weights: Dict[str, float]) -> str:
        """
        基于权重的随机选择（创意摇奖）
        """
        if not weights:
            return list(weights.keys())[0] if weights else ""
        
        # 归一化权重
        total_weight = sum(weights.values())
        if total_weight == 0:
            return random.choice(list(weights.keys()))
        
        # 生成随机数并选择
        rand_val = random.uniform(0, total_weight)
        cumulative = 0
        
        for choice, weight in weights.items():
            cumulative += weight
            if rand_val <= cumulative:
                return choice
        
        return list(weights.keys())[-1]  # 兜底
    
    def generate_style_params(self, scene_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成风格化参数 - 实现创意摇奖流程
        """
        logger.info(f"开始为场景生成风格参数: {scene_data}")
        
        # 步骤1: 分析用户画像倾向
        persona_bias = self.analyze_persona_bias(scene_data)
        logger.info(f"用户画像分析结果: {persona_bias}")
        
        # 步骤2: 对每个参数类别进行创意摇奖
        style_params = {}
        
        for param_type, base_weights in self.base_weights.items():
            # 应用动态权重调整
            adjusted_weights = self.apply_weight_modifiers(
                base_weights, persona_bias, scene_data
            )
            
            # 创意摇奖
            chosen_value = self.weighted_random_choice(adjusted_weights)
            style_params[param_type] = chosen_value
            
            logger.info(f"{param_type} 摇奖结果: {chosen_value}")
        
        # 步骤3: 生成约束参数
        style_params['word_count_target'] = random.randint(100, 800)
        style_params['image_count_target'] = random.randint(0, 5)
        
        # 步骤4: 生成镜头语言参数（根据基调、内容、随机参数共同决定）
        cinematography_params = self.generate_cinematography_params(
            style_params, scene_data, persona_bias
        )
        style_params.update(cinematography_params)
        
        # 添加画像分析结果
        style_params['persona_analysis'] = persona_bias
        
        logger.info(f"最终风格参数: {style_params}")
        return style_params
    
    def generate_cinematography_params(self, style_params: Dict[str, Any], scene_data: Dict[str, Any], persona_bias: Dict[str, Any]) -> Dict[str, Any]:
        """
        根据基调、内容、随机参数动态生成镜头语言参数
        这是连接文字与画面的创意桥梁
        """
        tone = style_params.get('tone', '温暖/亲和')
        emotion_curve = style_params.get('emotion_curve', '平静→愉悦')
        core_theme = scene_data.get('coreTheme', '智能家居控制')
        automation_level = scene_data.get('automationLevel', 'L2')
        location = scene_data.get('locationBackground', '中国')
        main_persona = persona_bias.get('main_persona', 'lifestyle_seeker')
        
        # 1. 视觉风格 (Style) - 根据文本的口吻和情绪曲线推断
        visual_style_mapping = {
            '温暖/亲和': ['温暖家居风', '治愈系风格', '温馨生活风'],
            '活泼/俏皮': ['明快现代风', '年轻活力风', '色彩丰富风'],
            '干练/专业': ['简约现代风', '商务风格', '极简设计风'],
            '冷静/克制': ['极简冷调风', '工业设计风', '理性科技风'],
            '纪实/客观': ['自然纪实风', '生活化风格', '真实记录风']
        }
        
        # 2. 光照/氛围 (Lighting/Mood) - 根据故事的时间、情绪推断
        lighting_mood_mapping = {
            '温暖/亲和': ['温暖日光', '黄昏暖光', '柔和室内光'],
            '活泼/俏皮': ['明亮自然光', '清晨阳光', '活力照明'],
            '干练/专业': ['清晰日光', '专业照明', '明亮办公光'],
            '冷静/克制': ['冷调光线', '理性照明', '简洁光影'],
            '纪实/客观': ['自然光线', '真实环境光', '朴实照明']
        }
        
        # 3. 构图焦点 (Composition Focus) - 根据文本中描述的核心动作或对象推断
        composition_focus_mapping = {
            '安全监控与出入管理': ['门锁特写', '安全设备', '出入细节'],
            '环境控制': ['温控设备', '环境氛围', '舒适空间'],
            '照明控制': ['灯光效果', '光影变化', '照明细节'],
            '娱乐控制': ['娱乐设备', '休闲时光', '生活享受'],
            '智能家居控制': ['设备交互', '生活场景', '智能细节']
        }
        
        # 4. 人物呈现 (Human Presence) - 根据文本的视角和情节推断
        human_presence_mapping = {
            'family_guardian': ['温馨家庭互动', '亲子时光', '家庭温暖'],
            'tech_enthusiast': ['科技体验者', '创新使用者', '技术探索'],
            'lifestyle_seeker': ['品质生活', '享受时光', '优雅生活'],
            'efficiency_maximizer': ['高效操作', '便捷体验', '智能协助'],
            'beginner': ['学习体验', '简单操作', '友好引导'],
            'pet_lover': ['宠物陪伴', '温馨互动', '生活伴侣']
        }
        
        # 5. 关键元素提取 - 根据核心设备和主题
        key_elements_base = ['智能设备', '现代家居', '生活场景']
        if 'coreDevice' in scene_data:
            key_elements_base.append(scene_data['coreDevice'])
        
        # 随机选择各参数
        visual_style = random.choice(visual_style_mapping.get(tone, ['现代家居风']))
        lighting_mood = random.choice(lighting_mood_mapping.get(tone, ['自然光线']))
        composition_focus = random.choice(composition_focus_mapping.get(core_theme, ['生活细节']))
        human_presence = random.choice(human_presence_mapping.get(main_persona, ['温馨家庭互动']))
        
        # 根据情绪曲线调整氛围
        if '→' in emotion_curve:
            start_emotion, end_emotion = emotion_curve.split('→')
            if '紧张' in start_emotion or '凌乱' in start_emotion:
                lighting_mood = lighting_mood.replace('温暖', '略显紧张的')
                composition_focus = '从' + composition_focus + '到有序状态'
        
        return {
            'visual_style': visual_style,
            'lighting_mood': lighting_mood,
            'composition_focus': composition_focus,
            'human_presence': human_presence,
            'key_elements': key_elements_base
        }

def call_gemini_api(prompt: str) -> Dict[str, Any]:
    """
    调用Gemini大模型API
    """
    try:
        # 构建curl命令
        curl_command = [
            'curl', '-s', '--location', GEMINI_API_CONFIG['url'],
            '--header', f"version: {GEMINI_API_CONFIG['headers']['version']}",
            '--header', f"provider: {GEMINI_API_CONFIG['headers']['provider']}",
            '--header', f"model-id: {GEMINI_API_CONFIG['headers']['model-id']}",
            '--header', f"scene-id: {GEMINI_API_CONFIG['headers']['scene-id']}",
            '--header', f"stream: {GEMINI_API_CONFIG['headers']['stream']}",
            '--header', f"Content-Type: {GEMINI_API_CONFIG['headers']['Content-Type']}",
            '--data', json.dumps({"contents": [{"role": "user", "parts": {"text": prompt}}]})
        ]
        
        logger.info(f"调用Gemini API，prompt长度: {len(prompt)}")
        
        # 执行curl命令
        result = subprocess.run(curl_command, capture_output=True, text=True, timeout=90)
        
        if result.returncode != 0:
            logger.error(f"curl命令执行失败: {result.stderr}")
            return {"error": f"API调用失败: {result.stderr}"}
        
        # 解析响应
        response_data = json.loads(result.stdout)
        logger.info("Gemini API调用成功")
        
        return {"success": True, "data": response_data}
        
    except subprocess.TimeoutExpired:
        logger.error("API调用超时")
        return {"error": "API调用超时"}
    except json.JSONDecodeError as e:
        logger.error(f"JSON解析失败: {e}")
        return {"error": f"响应解析失败: {e}"}
    except Exception as e:
        logger.error(f"API调用异常: {e}")
        return {"error": f"API调用异常: {e}"}

# 创建风格DNA引擎实例
style_engine = StyleDNAEngine()

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查端点"""
    return jsonify({"status": "ok", "message": "智能导演创意工坊后端服务运行正常"})

@app.route('/api/style-sampling', methods=['POST'])
def style_sampling():
    """
    风格化抽样API端点
    接收剧本基石，返回智能推荐的风格参数
    """
    try:
        # 获取请求数据
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        scene_data = data.get('scene_data', {})
        if not scene_data:
            return jsonify({"error": "场景数据不能为空"}), 400
        
        logger.info(f"收到风格化抽样请求: {scene_data}")
        
        # 使用风格DNA引擎生成推荐参数
        style_params = style_engine.generate_style_params(scene_data)
        
        # 转换为前端期望的格式，使用下划线格式保持一致性
        frontend_params = {
            'structure_family': style_params.get('structure_family', 'Storyteller'),
            'perspective': style_params.get('perspective', '第一人称'),
            'tone': style_params.get('tone', '温暖/亲和'),
            'rhetoric': style_params.get('rhetoric', '拟人'),
            'emotion_curve': style_params.get('emotion_curve', '紧张→安心'),
            'word_count_target': style_params.get('word_count_target', 400),
            'image_count_target': style_params.get('image_count_target', 2),
            
            # 镜头语言参数（动态生成的值）
            'visual_style': style_params.get('visual_style', '现代家居风'),
            'lighting_mood': style_params.get('lighting_mood', '自然光线'),
            'composition_focus': style_params.get('composition_focus', '生活细节'),
            'human_presence': style_params.get('human_presence', '温馨家庭互动'),
            'key_elements': style_params.get('key_elements', ['智能设备', '现代家居']),
            
            # 画像分析结果
            'persona_analysis': style_params.get('persona_analysis', {})
        }
        
        return jsonify({
            'success': True,
            'style_params': frontend_params,
            'message': '风格化抽样完成'
        })
        
    except Exception as e:
        logger.error(f"风格化抽样异常: {e}")
        return jsonify({"error": f"服务器内部错误: {str(e)}"}), 500

@app.route('/api/text-analysis', methods=['POST'])
def text_analysis():
    """
    文本解析API端点 - 实现第一步的剧本基石解析
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "请求数据为空"}), 400
        
        input_text = data.get('input_text', '')
        if not input_text.strip():
            return jsonify({"error": "输入文本不能为空"}), 400
        
        logger.info(f"收到文本解析请求，文本长度: {len(input_text)}")
        
        # 构建详细的分析prompt，支持多种数据格式
        analysis_prompt = f"""
你是智能家居场景分析专家。请分析以下数据并提取"剧本基石"参数。

输入数据可能是：
1. 自然语言场景描述
2. 结构化设备配置数据（包含JSON、地理位置、房间信息等）
3. 混合格式的场景数据

场景数据:
{input_text}

分析要求：
- 如果包含地理位置信息（如美国、中国、North Carolina等），请提取准确的地理信息
- 如果包含设备配置信息（如custom_name、category_name等），请识别实际的设备类型
- 如果包含房间信息（如Bedroom、Kitchen等），请考虑场景复杂度
- 根据设备数量和功能复杂度判断自动化等级
- 基于设备组合和使用场景推断用户画像

返回JSON格式结果：
{{
    "coreTheme": "基于设备功能和场景的核心主题（如：智能照明与氛围、安全监控、环境控制等）",
    "automationLevel": "基于复杂度：L1(单设备基础)/L2(场景联动)/L3(多设备协同)/L4(智能决策)",
    "locationBackground": "从数据中提取的准确地理位置：国家，州/省，城市",
    "coreDevice": "从设备配置中识别的主要设备类型（使用通用名称）",
    "userProfile": {{
        "target": "基于设备复杂度和功能特征推断的用户类型",
        "preference": "根据场景和设备配置推断的使用需求"
    }}
}}

重要：
1. 必须基于输入数据的实际内容进行分析，提取真实的地理位置和设备信息
2. 只返回JSON格式结果，不要添加任何解释性文字
3. JSON必须是有效的标准格式

请直接返回JSON：
"""
        
        # 调用大模型API
        api_result = call_gemini_api(analysis_prompt)
        
        if "error" in api_result:
            # 如果API调用失败，返回模拟数据
            logger.warning(f"API调用失败，使用模拟数据: {api_result['error']}")
            mock_result = {
                "coreTheme": "环境舒适",
                "automationLevel": "L2 (场景联动)",
                "locationBackground": "中国，广东省，深圳市",
                "coreDevice": "温湿度传感器, 空调设备",
                "userProfile": {
                    "target": "生活品质追求者",
                    "preference": "注重生活舒适度和便捷性"
                }
            }
            return jsonify({
                'success': True,
                'analysis_result': mock_result,
                'message': '文本解析完成（模拟数据）'
            })
        
        # 尝试从API响应中提取结果
        try:
            api_response = api_result.get('data', {})
            logger.info(f"Gemini API响应: {api_response}")
            
            # 提取candidates中的content文本
            candidates = api_response.get('candidates', [])
            if not candidates:
                raise Exception("API响应中没有candidates")
            
            content = candidates[0].get('content', {})
            parts = content.get('parts', [])
            if not parts:
                raise Exception("API响应中没有content parts")
            
            response_text = parts[0].get('text', '')
            if not response_text:
                raise Exception("API响应中没有text内容")
            
            logger.info(f"提取到API响应文本，长度: {len(response_text)}")
            
            # 尝试解析JSON格式的响应
            import re
            
            # 先记录原始响应以便调试
            logger.info(f"API原始响应前500字符: {response_text[:500]}")
            
            # 多种方式提取JSON
            analysis_result = None
            
            # 方法1: 查找```json块
            json_block_match = re.search(r'```json\s*\n(.*?)\n```', response_text, re.DOTALL)
            if json_block_match:
                try:
                    json_str = json_block_match.group(1).strip()
                    analysis_result = json.loads(json_str)
                    logger.info("成功从```json块解析JSON")
                except:
                    pass
            
            # 方法2: 查找最后一个完整的JSON对象
            if not analysis_result:
                json_matches = re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', response_text)
                for json_candidate in reversed(json_matches):  # 从后往前尝试
                    try:
                        analysis_result = json.loads(json_candidate)
                        logger.info("成功从JSON候选中解析")
                        break
                    except:
                        continue
            
            # 方法3: 查找包含特定字段的JSON
            if not analysis_result:
                json_match = re.search(r'\{[^{}]*"coreTheme"[^{}]*\}', response_text, re.DOTALL)
                if json_match:
                    try:
                        json_str = json_match.group()
                        analysis_result = json.loads(json_str)
                        logger.info("成功从特定字段JSON解析")
                    except:
                        pass
            
            if analysis_result:
                logger.info("成功解析API返回的JSON结果")
            else:
                # 如果没有找到JSON，使用模拟数据
                logger.warning("API响应中未找到JSON格式，使用模拟数据")
                analysis_result = {
                    "coreTheme": "智能安全",
                    "automationLevel": "L2 (场景联动)",
                    "locationBackground": "中国，广东省，深圳市",
                    "coreDevice": "智能门锁, 人体传感器",
                    "userProfile": {
                        "target": "家庭守护者",
                        "preference": "重视家庭安全和便捷管理"
                    }
                }
            
            return jsonify({
                'success': True,
                'analysis_result': analysis_result,
                'message': '文本解析完成'
            })
            
        except Exception as parse_error:
            logger.error(f"API响应解析失败: {parse_error}")
            return jsonify({"error": "API响应解析失败"}), 500
        
    except Exception as e:
        logger.error(f"文本解析异常: {e}")
        return jsonify({"error": f"服务器内部错误: {str(e)}"}), 500

@app.route('/api/prompt-generation', methods=['POST'])
def generate_prompts():
    """根据风格参数和原始文本生成故事创作和图片生成的prompt"""
    try:
        data = request.get_json()
        style_params = data.get('styleParams', {})
        analysis_result = data.get('analysisResult', {})
        original_text = data.get('originalText', '')
        
        if not style_params:
            return jsonify({"error": "风格参数不能为空"}), 400
            
        logger.info(f"收到Prompt生成请求，风格参数: {style_params}")
        
        # 构建文本创作prompt
        text_prompt = build_text_generation_prompt(style_params, analysis_result, original_text)
        
        # 调用大模型生成最终的文本创作prompt
        api_result = call_gemini_api(text_prompt)
        
        if "error" in api_result:
            logger.warning(f"API调用失败，使用模拟数据: {api_result['error']}")
            # 返回模拟的prompt结果
            mock_result = generate_mock_prompts(style_params, analysis_result)
            return jsonify({
                'success': True,
                'prompts': mock_result,
                'message': 'Prompt生成完成（模拟数据）'
            })
        
        # 解析API响应获取生成的prompt
        try:
            logger.info(f"API完整响应: {api_result}")
            
            # 兼容新旧API响应格式
            if 'data' in api_result and api_result['data']:
                api_data = api_result['data']
            else:
                api_data = api_result
            
            candidates = api_data.get('candidates', [])
            if not candidates:
                raise Exception(f"API响应中没有candidates，响应: {api_result}")
            
            content = candidates[0].get('content', {})
            parts = content.get('parts', [])
            if not parts:
                raise Exception(f"API响应中没有content parts，content: {content}")
            
            response_text = parts[0].get('text', '')
            if not response_text:
                raise Exception(f"API响应中没有text内容，parts: {parts}")
            
            logger.info(f"收到Prompt生成响应，长度: {len(response_text)}")
            
            # 解析生成的prompt结果
            prompts_result = parse_generated_prompts(response_text, style_params)
            
            return jsonify({
                'success': True,
                'prompts': prompts_result,
                'message': 'Prompt生成完成'
            })
            
        except Exception as parse_error:
            logger.error(f"Prompt生成响应解析失败: {parse_error}")
            logger.error(f"原始API响应: {api_result}")
            # 降级到模拟数据
            mock_result = generate_mock_prompts(style_params, analysis_result)
            return jsonify({
                'success': True,
                'prompts': mock_result,
                'message': 'Prompt生成完成（降级处理）'
            })
        
    except Exception as e:
        logger.error(f"Prompt生成异常: {e}")
        return jsonify({"error": f"服务器内部错误: {str(e)}"}), 500

@app.route('/api/story-generation', methods=['POST'])
def story_generation():
    """
    第四步：故事生成
    根据生成的prompt调用大模型生成最终的故事文本
    """
    try:
        data = request.get_json()
        text_prompt = data.get('textPrompt', '')
        style_params = data.get('styleParams', {})
        
        if not text_prompt:
            return jsonify({"error": "文本创作prompt不能为空"}), 400
            
        logger.info(f"收到故事生成请求，prompt长度: {len(text_prompt)}")
        
        # 调用大模型生成故事文本
        api_result = call_gemini_api(text_prompt)
        
        if not api_result.get('success'):
            # 返回模拟的故事结果
            mock_result = generate_mock_story(text_prompt, style_params)
            return jsonify({
                'success': True,
                'story': mock_result,
                'message': '故事生成完成（模拟数据）'
            })
        
        # 解析API响应获取生成的故事
        try:
            logger.info(f"API完整响应: {api_result}")
            
            # 兼容新旧API响应格式
            if 'data' in api_result and api_result['data']:
                api_data = api_result['data']
            else:
                api_data = api_result
            
            candidates = api_data.get('candidates', [])
            if not candidates:
                raise Exception(f"API响应中没有candidates，响应: {api_result}")
            
            content = candidates[0].get('content', {})
            parts = content.get('parts', [])
            if not parts:
                raise Exception(f"API响应中没有content parts，content: {content}")
            
            response_text = parts[0].get('text', '')
            if not response_text:
                raise Exception(f"API响应中没有文本内容，parts: {parts}")
            
            logger.info(f"收到故事生成响应，长度: {len(response_text)}")
            
            # 处理生成的故事文本
            story_result = process_generated_story(response_text, style_params)
            
            return jsonify({
                'success': True,
                'story': story_result,
                'message': '故事生成完成'
            })
            
        except Exception as parse_error:
            logger.error(f"故事生成响应解析失败: {str(parse_error)}")
            logger.error(f"原始API响应: {api_result}")
            
            # 降级到模拟数据
            mock_result = generate_mock_story(text_prompt, style_params)
            return jsonify({
                'success': True,
                'story': mock_result,
                'message': '故事生成完成（模拟数据）'
            })
            
    except Exception as e:
        logger.error(f"故事生成异常: {e}")
        return jsonify({"error": f"服务器内部错误: {str(e)}"}), 500

def build_text_generation_prompt(style_params, analysis_result, original_text):
    """构建文本生成的prompt指令，按照用户要求的精确格式"""
    
    # 基本场景信息
    core_theme = analysis_result.get('coreTheme', '智能家居控制')
    automation_level = analysis_result.get('automationLevel', 'L2')
    location = analysis_result.get('locationBackground', '中国')
    core_device = analysis_result.get('coreDevice', '智能设备')
    user_profile = analysis_result.get('userProfile', {})
    
    # 风格参数 (兼容前端的驼峰命名和后端的下划线命名)
    structure_family = style_params.get('structure_family') or style_params.get('structureFamily', 'Storyteller')
    perspective = style_params.get('perspective', '第三人称')
    tone = style_params.get('tone', '温暖/亲和')
    rhetoric = style_params.get('rhetoric', '比喻')
    emotion_curve = style_params.get('emotion_curve') or style_params.get('emotionCurve', '平静→愉悦')
    word_count = style_params.get('word_count_target') or style_params.get('wordCountTarget', 300)
    image_count = style_params.get('image_count_target') or style_params.get('imageCountTarget', 2)
    
    # 从原始文本中提取关键的场景描述
    scene_description = extract_scene_description(original_text, core_device, core_theme)
    
    # 根据用户画像确定角色描述
    role_description = get_role_description(user_profile, tone)
    
    # 构建情绪描述
    emotion_start, emotion_end = emotion_curve.split('→') if '→' in emotion_curve else [emotion_curve, emotion_curve]
    
    # 构建标准格式的prompt
    prompt = f"""请生成一个完整的故事创作指令，严格按照以下格式：

# Role: {role_description}
# Context: 你正在为一个智能家居App撰写一篇生活方式类的短文，分享一个让你在{location}的家中倍感舒适的{core_theme}场景。
# Scene Info:
{scene_description}
# Narrative Configuration: {{
  "generation_constraints": {{ "word_count_target": {word_count}, "image_count_target": {image_count} }},
  "structure_template": {{ "family": "{structure_family}", "headless": true }},
  "narrative_elements": {{
    "perspective": "{perspective}",
    "tone": "{tone}",
    "rhetoric": "{rhetoric}",
    "emotion_curve": "{emotion_curve}"
  }}
}}
# Task:
请以{perspective}视角，写一个约{word_count}字的、{tone}的故事。
你的口吻必须是{tone}的，充满对生活的热爱。
故事需要清晰地展现出从\"{emotion_start}\"到\"{emotion_end}\"的情感变化。

**【新增指令】在写作过程中，你必须在故事最关键的位置插入{image_count}个图片占位符：{', '.join([f'`[IMAGE_{i+1}]`' for i in range(image_count)])}。**
{generate_image_placement_instructions(emotion_curve, image_count)}

请直接输出这个完整的创作指令。"""

    return prompt

def extract_scene_description(original_text, core_device, core_theme):
    """从原始文本中提取场景描述"""
    
    # 简化原始文本，提取关键信息
    if len(original_text) > 200:
        # 如果文本很长，提取关键信息
        return f"# - 当{core_theme}相关的条件被触发时，{core_device}会自动执行相应的智能操作，提升生活便利性。"
    else:
        # 如果文本较短，直接使用
        return f"# - {original_text}"

def get_role_description(user_profile, tone):
    """根据用户画像和语调生成角色描述"""
    
    target = user_profile.get('target', '智能家居用户')
    
    # 根据语调匹配角色风格
    tone_role_mapping = {
        '温暖/亲和': f'一位{target}，注重生活品质的现代都市人',
        '活泼/俏皮': f'一位充满活力的{target}，热爱尝试新科技',
        '干练/专业': f'一位追求效率的{target}，善于利用科技优化生活',
        '冷静/克制': f'一位理性的{target}，注重实用性与品质',
        '纪实/客观': f'一位{target}，以客观视角分享真实的生活体验'
    }
    
    return tone_role_mapping.get(tone, f'一位{target}')

def generate_image_placement_instructions(emotion_curve, image_count):
    """根据情绪曲线生成图片放置指令"""
    
    if '→' not in emotion_curve:
        # 如果没有情绪变化，生成通用指令
        instructions = []
        for i in range(image_count):
            instructions.append(f"**- `[IMAGE_{i+1}]` 应该放在最能体现故事核心情节的段落。**")
        return '\n'.join(instructions)
    
    emotion_start, emotion_end = emotion_curve.split('→')
    emotion_start = emotion_start.strip()
    emotion_end = emotion_end.strip()
    
    instructions = []
    
    if image_count >= 1:
        instructions.append(f"**- `[IMAGE_1]` 应该放在最能体现'{emotion_start}'状态的段落。**")
    
    if image_count >= 2:
        instructions.append(f"**- `[IMAGE_{image_count}]` 应该放在最能展现'{emotion_end}'状态的段落。**")
    
    # 如果有更多图片，在中间插入过渡状态
    if image_count > 2:
        for i in range(2, image_count):
            instructions.insert(-1, f"**- `[IMAGE_{i}]` 应该放在情绪转换过程中的关键节点。**")
    
    return '\n'.join(instructions)

def parse_generated_prompts(response_text, style_params):
    """解析大模型生成的prompt响应"""
    
    # 提取文本创作指令
    text_prompt = response_text.strip()
    
    # 生成图片指令
    image_count = style_params.get('image_count_target', 2)
    image_prompts = generate_image_prompts(style_params, {})
    
    return {
        'textPrompt': text_prompt,
        'imagePrompts': image_prompts
    }

def generate_image_prompts(style_params, analysis_result):
    """根据动态生成的镜头语言参数生成图片创作指令"""
    
    # 从风格参数中获取动态生成的镜头语言参数
    visual_style = style_params.get('visual_style', '现代家居风')
    lighting_mood = style_params.get('lighting_mood', '自然光线')
    composition_focus = style_params.get('composition_focus', '生活细节')
    human_presence = style_params.get('human_presence', '温馨家庭互动')
    key_elements = style_params.get('key_elements', ['智能设备', '现代家居'])
    
    emotion_curve = style_params.get('emotion_curve', '平静→愉悦')
    image_count = style_params.get('image_count_target', 2)
    
    # 解析情绪曲线
    emotions = emotion_curve.split('→') if '→' in emotion_curve else [emotion_curve]
    
    image_prompts = []
    
    # 为每个情绪节点生成图片prompt
    for i in range(image_count):
        if i < len(emotions):
            emotion = emotions[i].strip()
        else:
            emotion = emotions[-1].strip()
        
        # 根据情绪调整镜头语言参数
        if "疲惫" in emotion or "凌乱" in emotion or "忙乱" in emotion or "紧张" in emotion or "混乱" in emotion:
            # 前状态：问题场景
            adjusted_lighting = lighting_mood.replace('温暖', '略显紧张的').replace('明亮', '昏暗的')
            adjusted_composition = f"展现{emotion}状态的{composition_focus}"
            current_key_elements = ['传统操作', '人工干预'] + key_elements
            current_human_presence = human_presence.replace('温馨', '忙碌的').replace('享受', '操作')
            
            prompt = f"""镜头语言分析:
视觉风格: {visual_style}，略显{emotion}的生活状态
光照/氛围: {adjusted_lighting}，营造{emotion}感
构图焦点: {adjusted_composition}
关键元素: {', '.join(current_key_elements)}
人物呈现: {current_human_presence}

为 [IMAGE_{i+1}] 生成的图片Prompt:
一张真实的生活照片：展现{emotion}状态下的智能家居场景，{adjusted_composition}，体现智能化前的传统操作方式。画面要传达出{emotion}的情绪状态和改变前的生活方式。

(A realistic lifestyle photo showing a smart home scene in a {emotion} state, {adjusted_composition}, demonstrating traditional operation methods before smart automation. The image should convey the {emotion} emotional state and lifestyle before the change.)"""
        
        elif "松弛" in emotion or "愉悦" in emotion or "舒适" in emotion or "解惑" in emotion or "安心" in emotion or "有序" in emotion or "掌控" in emotion:
            # 后状态：解决方案
            adjusted_composition = f"展现{emotion}状态的{composition_focus}"
            current_key_elements = ['智能化设备', '自动化场景'] + key_elements
            
            prompt = f"""镜头语言分析:
视觉风格: {visual_style}，呈现{emotion}的现代感
光照/氛围: {lighting_mood}，营造{emotion}的生活氛围
构图焦点: {adjusted_composition}
关键元素: {', '.join(current_key_elements)}
人物呈现: {human_presence}

为 [IMAGE_{i+1}] 生成的图片Prompt:
一张温馨的生活照片：展现{emotion}状态下的智能家居场景，{adjusted_composition}，体现智能化带来的便利与美好。画面要传达出{emotion}的情感满足和智能生活的品质提升。

(A warm lifestyle photo showing a smart home scene in a {emotion} state, {adjusted_composition}, demonstrating the convenience and beauty brought by smart automation. The image should convey {emotion} emotional satisfaction and improved quality of smart living.)"""
        
        else:
            # 中性状态或过渡状态
            prompt = f"""镜头语言分析:
视觉风格: {visual_style}，展现现代智能生活方式
光照/氛围: {lighting_mood}，营造现代科技感
构图焦点: {composition_focus}，突出智能设备与生活的融合
关键元素: {', '.join(key_elements)}
人物呈现: {human_presence}

为 [IMAGE_{i+1}] 生成的图片Prompt:
一张现代感的生活照片：展现{emotion}状态下的智能家居场景，{composition_focus}，体现科技与生活的完美融合。画面要传达出现代智能生活的便捷性和美好愿景。

(A modern lifestyle photo showing a smart home scene in a {emotion} state, {composition_focus}, demonstrating the perfect integration of technology and life. The image should convey the convenience and beautiful vision of modern smart living.)"""
        
        image_prompts.append(prompt)
    
    return image_prompts

def generate_mock_prompts(style_params, analysis_result):
    """生成模拟的prompt数据"""
    
    core_theme = analysis_result.get('coreTheme', '智能家居控制')
    perspective = style_params.get('perspective', '第三人称')
    tone = style_params.get('tone', '温暖/亲和')
    word_count = style_params.get('word_count_target', 300)
    image_count = style_params.get('image_count_target', 2)
    
    text_prompt = f"""# Role: 一位{tone}的{style_params.get('structure_family', 'Storyteller')}。
# Context: 你正在为一个智能家居App撰写一个关于{core_theme}的故事。
# Scene Info: 基于用户提供的智能家居场景数据进行创作。
# Task: 请以{perspective}视角，写一个约{word_count}字的故事，体现{style_params.get('emotion_curve', '平静→愉悦')}的情感变化。

在故事中适当位置插入{image_count}个图片占位符：{', '.join([f'[IMAGE_{i+1}]' for i in range(image_count)])}。"""
    
    image_prompts = generate_image_prompts(style_params, analysis_result)
    
    return {
        'textPrompt': text_prompt,
        'imagePrompts': image_prompts
    }

def process_generated_story(response_text, style_params):
    """处理大模型生成的故事文本"""
    
    # 清理和格式化故事文本
    story_text = response_text.strip()
    
    # 移除可能的markdown格式标记
    if story_text.startswith('```') and story_text.endswith('```'):
        lines = story_text.split('\n')
        story_text = '\n'.join(lines[1:-1])
    
    # 统计字数（中文字符）
    import re
    chinese_chars = re.findall(r'[\u4e00-\u9fff]', story_text)
    word_count = len(chinese_chars)
    
    # 统计图片占位符数量
    image_count = len(re.findall(r'\[IMAGE_\d+\]', story_text))
    
    # 提取图片占位符位置
    image_positions = []
    for match in re.finditer(r'\[IMAGE_(\d+)\]', story_text):
        image_positions.append({
            'placeholder': match.group(0),
            'index': int(match.group(1)),
            'position': match.start()
        })
    
    return {
        'text': story_text,
        'wordCount': word_count,
        'imageCount': image_count,
        'imagePositions': image_positions,
        'style': {
            'tone': style_params.get('tone', '温暖/亲和'),
            'perspective': style_params.get('perspective', '第一人称'),
            'emotionCurve': style_params.get('emotion_curve') or style_params.get('emotionCurve', '平静→愉悦')
        }
    }

def generate_mock_story(text_prompt, style_params):
    """生成模拟的故事数据"""
    
    tone = style_params.get('tone', '温暖/亲和')
    perspective = style_params.get('perspective', '第一人称')
    emotion_curve = style_params.get('emotion_curve') or style_params.get('emotionCurve', '平静→愉悦')
    word_count_target = style_params.get('word_count_target') or style_params.get('wordCountTarget', 300)
    image_count = style_params.get('image_count_target') or style_params.get('imageCountTarget', 2)
    
    # 根据情绪曲线生成示例故事
    emotions = emotion_curve.split('→') if '→' in emotion_curve else [emotion_curve]
    start_emotion = emotions[0].strip()
    end_emotion = emotions[-1].strip() if len(emotions) > 1 else start_emotion
    
    mock_story = f"""每当{start_emotion}的时刻来临，我总是能在智能家居的温柔陪伴下找到内心的平静。

{f'[IMAGE_1]' if image_count >= 1 else ''}

{perspective}的生活体验让我深深感受到，科技不仅仅是冰冷的工具，更是生活中的贴心伙伴。那种从{start_emotion}逐渐转向{end_emotion}的情感变化，就像智能设备悄无声息地为我营造着完美的生活氛围。

{f'[IMAGE_2]' if image_count >= 2 else ''}

现在，每当我回到家中，都能感受到这种{end_emotion}的美好时光。{tone}的生活态度让我明白，真正的智能生活不在于技术的复杂，而在于它能给我们带来的简单快乐。

{f'[IMAGE_3]' if image_count >= 3 else ''}

这就是我与智能家居的故事，一个充满{tone}情感的现代生活写照。"""
    
    return process_generated_story(mock_story, style_params)

# Vercel serverless function handler
def handler(event, context):
    """Vercel serverless function entry point"""
    return app

if __name__ == '__main__':
    logger.info("启动智能导演创意工坊后端服务...")
    app.run(host='0.0.0.0', port=5001, debug=True)
