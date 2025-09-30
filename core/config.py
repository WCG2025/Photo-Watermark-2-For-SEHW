"""配置管理模块"""
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_dir: str = "config"):
        """
        初始化配置管理器
        
        Args:
            config_dir: 配置文件夹路径
        """
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.templates_dir = self.config_dir / "templates"
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        
        self.settings_file = self.config_dir / "settings.json"
        self.last_config_file = self.config_dir / "last_config.json"
    
    def save_template(self, name: str, config: Dict[str, Any]) -> bool:
        """
        保存水印模板
        
        Args:
            name: 模板名称
            config: 配置字典
        
        Returns:
            是否成功
        """
        try:
            template_file = self.templates_dir / f"{name}.json"
            config['name'] = name
            config['created_at'] = datetime.now().isoformat()
            
            with open(template_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            return True
        except Exception as e:
            print(f"保存模板失败: {e}")
            return False
    
    def load_template(self, name: str) -> Optional[Dict[str, Any]]:
        """
        加载水印模板
        
        Args:
            name: 模板名称
        
        Returns:
            配置字典，失败返回None
        """
        try:
            template_file = self.templates_dir / f"{name}.json"
            if not template_file.exists():
                return None
            
            with open(template_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载模板失败: {e}")
            return None
    
    def delete_template(self, name: str) -> bool:
        """
        删除水印模板
        
        Args:
            name: 模板名称
        
        Returns:
            是否成功
        """
        try:
            template_file = self.templates_dir / f"{name}.json"
            if template_file.exists():
                template_file.unlink()
                return True
            return False
        except Exception as e:
            print(f"删除模板失败: {e}")
            return False
    
    def list_templates(self) -> List[str]:
        """
        列出所有模板
        
        Returns:
            模板名称列表
        """
        try:
            templates = []
            for file in self.templates_dir.glob("*.json"):
                templates.append(file.stem)
            return sorted(templates)
        except Exception as e:
            print(f"列出模板失败: {e}")
            return []
    
    def save_last_config(self, config: Dict[str, Any]) -> bool:
        """
        保存最后使用的配置
        
        Args:
            config: 配置字典
        
        Returns:
            是否成功
        """
        try:
            with open(self.last_config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存最后配置失败: {e}")
            return False
    
    def load_last_config(self) -> Optional[Dict[str, Any]]:
        """
        加载最后使用的配置
        
        Returns:
            配置字典，失败返回None
        """
        try:
            if not self.last_config_file.exists():
                return None
            
            with open(self.last_config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载最后配置失败: {e}")
            return None
    
    def save_settings(self, settings: Dict[str, Any]) -> bool:
        """
        保存应用设置
        
        Args:
            settings: 设置字典
        
        Returns:
            是否成功
        """
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存设置失败: {e}")
            return False
    
    def load_settings(self) -> Dict[str, Any]:
        """
        加载应用设置
        
        Returns:
            设置字典
        """
        try:
            if not self.settings_file.exists():
                return self.get_default_settings()
            
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载设置失败: {e}")
            return self.get_default_settings()
    
    @staticmethod
    def get_default_settings() -> Dict[str, Any]:
        """
        获取默认设置
        
        Returns:
            默认设置字典
        """
        return {
            'output_format': 'png',
            'jpeg_quality': 95,
            'filename_prefix': '',
            'filename_suffix': '_watermarked',
            'auto_load_last_config': True,
            'default_opacity': 0.7,
            'default_scale': 1.0,
            'default_rotation': 0.0,
            'default_position': 'bottom-right'
        }
    
    @staticmethod
    def get_default_watermark_config() -> Dict[str, Any]:
        """
        获取默认水印配置
        
        Returns:
            默认水印配置字典
        """
        return {
            'type': 'text',  # 'text' or 'image'
            'text': 'Sample Watermark',
            'font_size': 48,
            'color': (255, 255, 255),
            'image_path': '',
            'position': (20, 20),
            'preset_position': 'bottom-right',
            'opacity': 0.7,
            'scale': 1.0,
            'rotation': 0.0
        }
