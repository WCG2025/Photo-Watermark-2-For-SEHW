"""
水印处理核心模块
提供图片水印和文本水印功能
"""

from PIL import Image, ImageDraw, ImageFont
import math


class WatermarkProcessor:
    """水印处理器"""
    
    @staticmethod
    def apply_image_watermark(base_image, watermark_image, position, opacity=100, rotation=0, scale=1.0):
        """
        应用图片水印
        
        Args:
            base_image: PIL Image对象，底图
            watermark_image: PIL Image对象，水印图片
            position: tuple (x, y)，水印位置
            opacity: int 0-100，透明度百分比
            rotation: float，旋转角度
            scale: float，缩放比例
            
        Returns:
            PIL Image对象，添加水印后的图片
        """
        # 创建底图副本
        result = base_image.copy().convert('RGBA')
        
        # 处理水印图片
        watermark = watermark_image.copy().convert('RGBA')
        
        # 缩放水印
        if scale != 1.0:
            new_size = (int(watermark.width * scale), int(watermark.height * scale))
            watermark = watermark.resize(new_size, Image.Resampling.LANCZOS)
        
        # 旋转水印
        if rotation != 0:
            watermark = watermark.rotate(rotation, expand=True, resample=Image.Resampling.BICUBIC)
        
        # 调整透明度
        if opacity < 100:
            alpha = watermark.split()[3]
            alpha = alpha.point(lambda p: int(p * opacity / 100))
            watermark.putalpha(alpha)
        
        # 计算粘贴位置（居中对齐）
        paste_x = int(position[0] - watermark.width / 2)
        paste_y = int(position[1] - watermark.height / 2)
        
        # 创建透明层
        layer = Image.new('RGBA', result.size, (0, 0, 0, 0))
        layer.paste(watermark, (paste_x, paste_y), watermark)
        
        # 合成图片
        result = Image.alpha_composite(result, layer)
        
        return result
    
    @staticmethod
    def text_to_image(text, font_size=48, color=(0, 0, 0, 255), font_family='msyh.ttc'):
        """
        将文本转换为图片
        
        Args:
            text: str，文本内容
            font_size: int，字体大小
            color: tuple (R, G, B, A)，字体颜色
            font_family: str，字体文件路径或名称
            
        Returns:
            PIL Image对象，包含文本的透明背景图片
        """
        try:
            # 尝试加载微软雅黑字体
            font = ImageFont.truetype(font_family, font_size)
        except:
            try:
                # Windows下的备选字体路径
                font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', font_size)
            except:
                # 如果找不到，使用默认字体
                font = ImageFont.load_default()
        
        # 创建临时图片来测量文本大小
        temp_img = Image.new('RGBA', (1, 1), (0, 0, 0, 0))
        draw = ImageDraw.Draw(temp_img)
        
        # 获取文本边界框
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # 添加一些边距
        padding = 10
        img_width = text_width + padding * 2
        img_height = text_height + padding * 2
        
        # 创建透明背景图片
        text_image = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(text_image)
        
        # 绘制文本
        draw.text((padding - bbox[0], padding - bbox[1]), text, font=font, fill=color)
        
        return text_image
    
    @staticmethod
    def apply_text_watermark(base_image, text, position, font_size=48, color=(0, 0, 0, 255), 
                           opacity=100, rotation=0):
        """
        应用文本水印（通过先转换为图片再调用图片水印函数）
        
        Args:
            base_image: PIL Image对象，底图
            text: str，水印文本
            position: tuple (x, y)，水印位置
            font_size: int，字体大小
            color: tuple (R, G, B, A)，字体颜色
            opacity: int 0-100，透明度百分比
            rotation: float，旋转角度
            
        Returns:
            PIL Image对象，添加水印后的图片
        """
        # 将文本转换为图片
        text_image = WatermarkProcessor.text_to_image(text, font_size, color)
        
        # 调用图片水印函数
        return WatermarkProcessor.apply_image_watermark(
            base_image, text_image, position, opacity, rotation, scale=1.0
        )
    
    @staticmethod
    def get_preset_position(image_width, image_height, watermark_width, watermark_height, position_name):
        """
        获取预设位置坐标（九宫格）
        
        Args:
            image_width: int，底图宽度
            image_height: int，底图高度
            watermark_width: int，水印宽度
            watermark_height: int，水印高度
            position_name: str，位置名称（top-left, top-center, top-right, middle-left, 
                          middle-center, middle-right, bottom-left, bottom-center, bottom-right）
            
        Returns:
            tuple (x, y)，位置坐标（中心点）
        """
        margin = 20  # 边距
        
        positions = {
            'top-left': (margin + watermark_width // 2, margin + watermark_height // 2),
            'top-center': (image_width // 2, margin + watermark_height // 2),
            'top-right': (image_width - margin - watermark_width // 2, margin + watermark_height // 2),
            'middle-left': (margin + watermark_width // 2, image_height // 2),
            'middle-center': (image_width // 2, image_height // 2),
            'middle-right': (image_width - margin - watermark_width // 2, image_height // 2),
            'bottom-left': (margin + watermark_width // 2, image_height - margin - watermark_height // 2),
            'bottom-center': (image_width // 2, image_height - margin - watermark_height // 2),
            'bottom-right': (image_width - margin - watermark_width // 2, 
                           image_height - margin - watermark_height // 2),
        }
        
        return positions.get(position_name, (image_width // 2, image_height // 2))


class ImageExporter:
    """图片导出器"""
    
    @staticmethod
    def export_image(image, output_path, format='JPEG', quality=95, resize=None):
        """
        导出图片
        
        Args:
            image: PIL Image对象
            output_path: str，输出路径
            format: str，输出格式（JPEG或PNG）
            quality: int，JPEG质量（0-100）
            resize: tuple (width, height) or dict {'width': w, 'height': h, 'percent': p}，
                   调整尺寸参数
            
        Returns:
            bool，是否成功
        """
        try:
            result = image.copy()
            
            # 调整尺寸
            if resize:
                if isinstance(resize, dict):
                    if 'percent' in resize:
                        percent = resize['percent']
                        new_width = int(result.width * percent / 100)
                        new_height = int(result.height * percent / 100)
                    elif 'width' in resize and 'height' in resize:
                        new_width = resize['width']
                        new_height = resize['height']
                    elif 'width' in resize:
                        new_width = resize['width']
                        new_height = int(result.height * new_width / result.width)
                    elif 'height' in resize:
                        new_height = resize['height']
                        new_width = int(result.width * new_height / result.height)
                    else:
                        new_width, new_height = result.width, result.height
                else:
                    new_width, new_height = resize
                
                result = result.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 转换格式并保存
            if format.upper() == 'JPEG':
                # JPEG不支持透明度，需要转换为RGB
                if result.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', result.size, (255, 255, 255))
                    if result.mode == 'P':
                        result = result.convert('RGBA')
                    background.paste(result, mask=result.split()[3] if result.mode == 'RGBA' else None)
                    result = background
                result.save(output_path, format='JPEG', quality=quality)
            else:  # PNG
                result.save(output_path, format='PNG')
            
            return True
        except Exception as e:
            print(f"导出失败: {e}")
            return False
