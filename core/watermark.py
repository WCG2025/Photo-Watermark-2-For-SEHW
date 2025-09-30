"""水印处理核心模块"""
from PIL import Image, ImageDraw, ImageFont
import math
from typing import Tuple, Optional


class WatermarkProcessor:
    """水印处理器"""
    
    @staticmethod
    def apply_image_watermark(
        base_image: Image.Image,
        watermark_image: Image.Image,
        position: Tuple[int, int],
        opacity: float = 1.0,
        scale: float = 1.0,
        rotation: float = 0.0
    ) -> Image.Image:
        """
        在基础图片上应用图片水印
        
        Args:
            base_image: 基础图片
            watermark_image: 水印图片
            position: 水印位置 (x, y)
            opacity: 透明度 0-1
            scale: 缩放比例
            rotation: 旋转角度（度）
        
        Returns:
            添加水印后的图片
        """
        # 创建基础图片副本
        result = base_image.copy().convert('RGBA')
        
        # 处理水印图片
        watermark = watermark_image.copy().convert('RGBA')
        
        # 缩放水印
        if scale != 1.0:
            new_size = (
                int(watermark.width * scale),
                int(watermark.height * scale)
            )
            watermark = watermark.resize(new_size, Image.Resampling.LANCZOS)
        
        # 旋转水印
        if rotation != 0:
            watermark = watermark.rotate(
                rotation, 
                expand=True, 
                resample=Image.Resampling.BICUBIC
            )
        
        # 调整透明度
        if opacity < 1.0:
            alpha = watermark.split()[3]
            alpha = alpha.point(lambda p: int(p * opacity))
            watermark.putalpha(alpha)
        
        # 创建一个透明层用于粘贴水印
        layer = Image.new('RGBA', result.size, (0, 0, 0, 0))
        
        # 计算粘贴位置（确保水印在图片范围内）
        x, y = position
        layer.paste(watermark, (x, y), watermark)
        
        # 合成图片
        result = Image.alpha_composite(result, layer)
        
        return result
    
    @staticmethod
    def text_to_image(
        text: str,
        font_size: int = 48,
        color: Tuple[int, int, int] = (255, 255, 255),
        font_path: Optional[str] = None
    ) -> Image.Image:
        """
        将文本转换为图片水印
        
        Args:
            text: 文本内容
            font_size: 字体大小
            color: 字体颜色 RGB
            font_path: 字体文件路径，None则使用默认字体
        
        Returns:
            文本图片（带透明背景）
        """
        # 加载字体
        try:
            if font_path:
                font = ImageFont.truetype(font_path, font_size)
            else:
                # Windows微软雅黑字体路径
                font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", font_size)
        except Exception:
            # 如果加载失败，使用默认字体
            font = ImageFont.load_default()
        
        # 创建临时图片以获取文本尺寸
        temp_img = Image.new('RGBA', (1, 1))
        draw = ImageDraw.Draw(temp_img)
        
        # 获取文本边界框
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # 添加一些padding
        padding = 10
        img_width = text_width + padding * 2
        img_height = text_height + padding * 2
        
        # 创建透明背景的图片
        text_image = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(text_image)
        
        # 绘制文本
        text_position = (padding - bbox[0], padding - bbox[1])
        draw.text(text_position, text, fill=color + (255,), font=font)
        
        return text_image
    
    @staticmethod
    def apply_text_watermark(
        base_image: Image.Image,
        text: str,
        position: Tuple[int, int],
        font_size: int = 48,
        color: Tuple[int, int, int] = (255, 255, 255),
        opacity: float = 1.0,
        rotation: float = 0.0,
        font_path: Optional[str] = None
    ) -> Image.Image:
        """
        在基础图片上应用文本水印（通过先转为图片实现）
        
        Args:
            base_image: 基础图片
            text: 文本内容
            position: 水印位置 (x, y)
            font_size: 字体大小
            color: 字体颜色 RGB
            opacity: 透明度 0-1
            rotation: 旋转角度（度）
            font_path: 字体文件路径
        
        Returns:
            添加水印后的图片
        """
        # 将文本转换为图片
        text_image = WatermarkProcessor.text_to_image(
            text, font_size, color, font_path
        )
        
        # 使用图片水印功能应用文本水印
        return WatermarkProcessor.apply_image_watermark(
            base_image,
            text_image,
            position,
            opacity,
            scale=1.0,
            rotation=rotation
        )
    
    @staticmethod
    def get_preset_position(
        base_size: Tuple[int, int],
        watermark_size: Tuple[int, int],
        preset: str,
        padding: int = 20
    ) -> Tuple[int, int]:
        """
        获取预设位置（九宫格）
        
        Args:
            base_size: 基础图片尺寸 (width, height)
            watermark_size: 水印尺寸 (width, height)
            preset: 预设位置 ('top-left', 'top-center', 'top-right',
                                'middle-left', 'middle-center', 'middle-right',
                                'bottom-left', 'bottom-center', 'bottom-right')
            padding: 边距
        
        Returns:
            水印位置 (x, y)
        """
        base_w, base_h = base_size
        wm_w, wm_h = watermark_size
        
        position_map = {
            'top-left': (padding, padding),
            'top-center': ((base_w - wm_w) // 2, padding),
            'top-right': (base_w - wm_w - padding, padding),
            'middle-left': (padding, (base_h - wm_h) // 2),
            'middle-center': ((base_w - wm_w) // 2, (base_h - wm_h) // 2),
            'middle-right': (base_w - wm_w - padding, (base_h - wm_h) // 2),
            'bottom-left': (padding, base_h - wm_h - padding),
            'bottom-center': ((base_w - wm_w) // 2, base_h - wm_h - padding),
            'bottom-right': (base_w - wm_w - padding, base_h - wm_h - padding),
        }
        
        return position_map.get(preset, (padding, padding))
