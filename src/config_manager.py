"""
配置管理模块
用于保存和加载水印模板配置
"""

import json
import os
from pathlib import Path


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_dir=None):
        """
        初始化配置管理器
        
        Args:
            config_dir: str，配置文件目录路径
        """
        if config_dir is None:
            # 默认使用用户目录下的配置文件夹
            config_dir = os.path.join(Path.home(), '.photo_watermark')
        
        self.config_dir = config_dir
        self.templates_dir = os.path.join(config_dir, 'templates')
        self.last_config_file = os.path.join(config_dir, 'last_config.json')
        
        # 确保目录存在
        os.makedirs(self.templates_dir, exist_ok=True)
    
    def save_template(self, template_name, config):
        """
        保存水印模板
        
        Args:
            template_name: str，模板名称
            config: dict，配置字典
            
        Returns:
            bool，是否成功
        """
        try:
            template_path = os.path.join(self.templates_dir, f"{template_name}.json")
            with open(template_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存模板失败: {e}")
            return False
    
    def load_template(self, template_name):
        """
        加载水印模板
        
        Args:
            template_name: str，模板名称
            
        Returns:
            dict，配置字典，失败返回None
        """
        try:
            template_path = os.path.join(self.templates_dir, f"{template_name}.json")
            if os.path.exists(template_path):
                with open(template_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return None
        except Exception as e:
            print(f"加载模板失败: {e}")
            return None
    
    def delete_template(self, template_name):
        """
        删除水印模板
        
        Args:
            template_name: str，模板名称
            
        Returns:
            bool，是否成功
        """
        try:
            template_path = os.path.join(self.templates_dir, f"{template_name}.json")
            if os.path.exists(template_path):
                os.remove(template_path)
            return True
        except Exception as e:
            print(f"删除模板失败: {e}")
            return False
    
    def list_templates(self):
        """
        列出所有模板
        
        Returns:
            list，模板名称列表
        """
        try:
            templates = []
            for file in os.listdir(self.templates_dir):
                if file.endswith('.json'):
                    templates.append(file[:-5])  # 去掉.json后缀
            return sorted(templates)
        except Exception as e:
            print(f"列出模板失败: {e}")
            return []
    
    def save_last_config(self, config):
        """
        保存上次使用的配置
        
        Args:
            config: dict，配置字典
            
        Returns:
            bool，是否成功
        """
        try:
            with open(self.last_config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存配置失败: {e}")
            return False
    
    def load_last_config(self):
        """
        加载上次使用的配置
        
        Returns:
            dict，配置字典，失败返回默认配置
        """
        try:
            if os.path.exists(self.last_config_file):
                with open(self.last_config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"加载配置失败: {e}")
        
        # 返回默认配置
        return self.get_default_config()
    
    @staticmethod
    def get_default_config():
        """
        获取默认配置
        
        Returns:
            dict，默认配置字典
        """
        return {
            'watermark_type': 'text',  # 'text' or 'image'
            'text': '水印文本',
            'font_size': 48,
            'color': [0, 0, 0, 255],  # RGBA
            'opacity': 80,
            'rotation': 0,
            'position': [100, 100],
            'preset_position': 'bottom-right',
            'watermark_image_path': '',
            'scale': 1.0,
            'output_format': 'PNG',
            'jpeg_quality': 95,
            'output_prefix': '',
            'output_suffix': '_watermarked',
            'resize_enabled': False,
            'resize_width': 0,
            'resize_height': 0,
            'resize_percent': 100,
        }
