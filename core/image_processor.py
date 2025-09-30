"""图片处理核心模块"""
from PIL import Image
import piexif
from pathlib import Path
from typing import Optional, Tuple, List
import os


class ImageProcessor:
    """图片处理器"""
    
    SUPPORTED_INPUT_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
    SUPPORTED_OUTPUT_FORMATS = {'.jpg', '.jpeg', '.png'}
    
    @staticmethod
    def load_image(file_path: str) -> Optional[Image.Image]:
        """
        加载图片
        
        Args:
            file_path: 图片文件路径
        
        Returns:
            PIL Image对象，失败返回None
        """
        try:
            img = Image.open(file_path)
            # 保持EXIF信息
            if hasattr(img, '_getexif') and img._getexif():
                return img
            return img
        except Exception as e:
            print(f"加载图片失败: {file_path}, 错误: {e}")
            return None
    
    @staticmethod
    def save_image(
        image: Image.Image,
        output_path: str,
        quality: int = 95,
        preserve_exif: bool = True,
        original_path: Optional[str] = None
    ) -> bool:
        """
        保存图片
        
        Args:
            image: PIL Image对象
            output_path: 输出路径
            quality: JPEG质量 (0-100)
            preserve_exif: 是否保留EXIF信息
            original_path: 原始图片路径（用于提取EXIF）
        
        Returns:
            是否成功
        """
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 转换格式
            ext = output_path.suffix.lower()
            if ext in ['.jpg', '.jpeg']:
                # JPEG不支持透明通道
                if image.mode in ('RGBA', 'LA', 'P'):
                    # 创建白色背景
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    if image.mode == 'P':
                        image = image.convert('RGBA')
                    background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
                    image = background
                elif image.mode != 'RGB':
                    image = image.convert('RGB')
                
                # 保存JPEG
                save_kwargs = {'quality': quality, 'optimize': True}
                
                # 保留EXIF
                if preserve_exif and original_path:
                    try:
                        exif_dict = piexif.load(original_path)
                        exif_bytes = piexif.dump(exif_dict)
                        save_kwargs['exif'] = exif_bytes
                    except Exception:
                        pass  # EXIF处理失败不影响保存
                
                image.save(str(output_path), 'JPEG', **save_kwargs)
            
            elif ext == '.png':
                # PNG支持透明通道
                if image.mode not in ('RGBA', 'RGB', 'L', 'LA'):
                    image = image.convert('RGBA')
                image.save(str(output_path), 'PNG', optimize=True)
            
            else:
                return False
            
            return True
        
        except Exception as e:
            print(f"保存图片失败: {output_path}, 错误: {e}")
            return False
    
    @staticmethod
    def resize_image(
        image: Image.Image,
        width: Optional[int] = None,
        height: Optional[int] = None,
        scale: Optional[float] = None
    ) -> Image.Image:
        """
        调整图片尺寸
        
        Args:
            image: PIL Image对象
            width: 目标宽度
            height: 目标高度
            scale: 缩放比例
        
        Returns:
            调整后的图片
        """
        if scale:
            new_width = int(image.width * scale)
            new_height = int(image.height * scale)
        elif width and height:
            new_width = width
            new_height = height
        elif width:
            new_width = width
            new_height = int(image.height * (width / image.width))
        elif height:
            new_height = height
            new_width = int(image.width * (height / image.height))
        else:
            return image
        
        return image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    @staticmethod
    def get_files_from_folder(folder_path: str) -> List[str]:
        """
        获取文件夹中的所有支持的图片文件
        
        Args:
            folder_path: 文件夹路径
        
        Returns:
            图片文件路径列表
        """
        folder = Path(folder_path)
        if not folder.is_dir():
            return []
        
        image_files = []
        for file in folder.rglob('*'):
            if file.is_file() and file.suffix.lower() in ImageProcessor.SUPPORTED_INPUT_FORMATS:
                image_files.append(str(file))
        
        return sorted(image_files)
    
    @staticmethod
    def generate_output_filename(
        original_path: str,
        output_folder: str,
        prefix: str = '',
        suffix: str = '',
        output_format: str = 'png'
    ) -> str:
        """
        生成输出文件名
        
        Args:
            original_path: 原始文件路径
            output_folder: 输出文件夹
            prefix: 文件名前缀
            suffix: 文件名后缀
            output_format: 输出格式
        
        Returns:
            输出文件路径
        """
        original = Path(original_path)
        filename = original.stem
        new_filename = f"{prefix}{filename}{suffix}.{output_format}"
        return str(Path(output_folder) / new_filename)
    
    @staticmethod
    def is_same_folder(path1: str, path2: str) -> bool:
        """
        判断两个路径是否在同一文件夹
        
        Args:
            path1: 路径1
            path2: 路径2
        
        Returns:
            是否在同一文件夹
        """
        try:
            return Path(path1).resolve().parent == Path(path2).resolve().parent
        except Exception:
            return False
