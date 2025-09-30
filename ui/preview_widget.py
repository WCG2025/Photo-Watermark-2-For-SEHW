"""预览窗口控件"""
from PySide6.QtWidgets import QLabel, QWidget
from PySide6.QtCore import Qt, Signal, QPoint, QRect
from PySide6.QtGui import QPixmap, QPainter, QImage, QPen, QColor
from PIL import Image
from typing import Optional, Tuple


class DraggablePreviewWidget(QLabel):
    """可拖拽预览窗口控件"""
    
    watermark_moved = Signal(int, int)  # 水印移动信号
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(400, 300)
        self.setStyleSheet("QLabel { background-color: #2b2b2b; }")
        
        # 图片相关
        self.original_image: Optional[Image.Image] = None
        self.watermark_image: Optional[Image.Image] = None
        self.preview_image: Optional[Image.Image] = None
        
        # 水印位置（相对于原图）
        self.watermark_position = (20, 20)
        
        # 拖拽状态
        self.dragging = False
        self.drag_start_pos = QPoint()
        self.watermark_start_pos = (0, 0)
        
        # 缩放比例（显示图片相对于原图）
        self.scale_ratio = 1.0
        
        # 水印边界框（用于判断点击）
        self.watermark_rect = QRect()
        
        self.setMouseTracking(True)
    
    def set_base_image(self, image: Image.Image):
        """设置基础图片"""
        self.original_image = image
        self.update_preview()
    
    def set_watermark_image(self, watermark: Image.Image):
        """设置水印图片"""
        self.watermark_image = watermark
        self.update_preview()
    
    def set_watermark_position(self, x: int, y: int):
        """设置水印位置"""
        self.watermark_position = (x, y)
        self.update_preview()
    
    def get_watermark_position(self) -> Tuple[int, int]:
        """获取水印位置"""
        return self.watermark_position
    
    def update_preview(self):
        """更新预览"""
        if not self.original_image:
            self.clear()
            return
        
        # 创建预览图
        preview = self.original_image.copy().convert('RGBA')
        
        # 如果有水印，添加水印
        if self.watermark_image:
            # 创建透明层
            layer = Image.new('RGBA', preview.size, (0, 0, 0, 0))
            x, y = self.watermark_position
            
            # 确保水印在图片范围内
            x = max(0, min(x, preview.width - self.watermark_image.width))
            y = max(0, min(y, preview.height - self.watermark_image.height))
            self.watermark_position = (x, y)
            
            layer.paste(self.watermark_image, (x, y), self.watermark_image)
            preview = Image.alpha_composite(preview, layer)
        
        self.preview_image = preview
        
        # 转换为QPixmap并显示
        qimage = self.pil_to_qimage(preview)
        pixmap = QPixmap.fromImage(qimage)
        
        # 缩放以适应窗口
        scaled_pixmap = pixmap.scaled(
            self.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        # 计算缩放比例
        self.scale_ratio = scaled_pixmap.width() / pixmap.width()
        
        self.setPixmap(scaled_pixmap)
        
        # 更新水印边界框（用于拖拽检测）
        self._update_watermark_rect()
    
    def _update_watermark_rect(self):
        """更新水印边界框"""
        if not self.watermark_image or not self.pixmap():
            self.watermark_rect = QRect()
            return
        
        # 计算显示图片的位置（居中）
        pixmap = self.pixmap()
        x_offset = (self.width() - pixmap.width()) // 2
        y_offset = (self.height() - pixmap.height()) // 2
        
        # 水印在显示图片中的位置
        wm_x = int(self.watermark_position[0] * self.scale_ratio) + x_offset
        wm_y = int(self.watermark_position[1] * self.scale_ratio) + y_offset
        wm_w = int(self.watermark_image.width * self.scale_ratio)
        wm_h = int(self.watermark_image.height * self.scale_ratio)
        
        self.watermark_rect = QRect(wm_x, wm_y, wm_w, wm_h)
    
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            # 检查是否点击在水印上
            if self.watermark_rect.contains(event.pos()):
                self.dragging = True
                self.drag_start_pos = event.pos()
                self.watermark_start_pos = self.watermark_position
                self.setCursor(Qt.ClosedHandCursor)
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.dragging:
            # 计算移动距离（考虑缩放）
            delta = event.pos() - self.drag_start_pos
            delta_x = int(delta.x() / self.scale_ratio)
            delta_y = int(delta.y() / self.scale_ratio)
            
            # 更新水印位置
            new_x = self.watermark_start_pos[0] + delta_x
            new_y = self.watermark_start_pos[1] + delta_y
            
            # 限制在图片范围内
            if self.original_image and self.watermark_image:
                max_x = self.original_image.width - self.watermark_image.width
                max_y = self.original_image.height - self.watermark_image.height
                new_x = max(0, min(new_x, max_x))
                new_y = max(0, min(new_y, max_y))
            
            self.watermark_position = (new_x, new_y)
            self.update_preview()
            
            # 发送信号
            self.watermark_moved.emit(new_x, new_y)
        else:
            # 更新鼠标光标
            if self.watermark_rect.contains(event.pos()):
                self.setCursor(Qt.OpenHandCursor)
            else:
                self.setCursor(Qt.ArrowCursor)
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.LeftButton:
            self.dragging = False
            self.setCursor(Qt.OpenHandCursor if self.watermark_rect.contains(event.pos()) else Qt.ArrowCursor)
    
    @staticmethod
    def pil_to_qimage(pil_image: Image.Image) -> QImage:
        """将PIL Image转换为QImage"""
        if pil_image.mode == 'RGB':
            r, g, b = pil_image.split()
            pil_image = Image.merge('RGB', (b, g, r))
            data = pil_image.tobytes('raw', 'RGB')
            qimage = QImage(data, pil_image.width, pil_image.height, QImage.Format_RGB888)
        elif pil_image.mode == 'RGBA':
            r, g, b, a = pil_image.split()
            pil_image = Image.merge('RGBA', (b, g, r, a))
            data = pil_image.tobytes('raw', 'RGBA')
            qimage = QImage(data, pil_image.width, pil_image.height, QImage.Format_RGBA8888)
        else:
            pil_image = pil_image.convert('RGBA')
            r, g, b, a = pil_image.split()
            pil_image = Image.merge('RGBA', (b, g, r, a))
            data = pil_image.tobytes('raw', 'RGBA')
            qimage = QImage(data, pil_image.width, pil_image.height, QImage.Format_RGBA8888)
        
        return qimage
    
    def resizeEvent(self, event):
        """窗口大小改变事件"""
        super().resizeEvent(event)
        if self.original_image:
            self.update_preview()
