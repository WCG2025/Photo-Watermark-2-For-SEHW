"""
GUI界面模块
使用PySide6实现水印应用的图形界面
"""

from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QPushButton, QLabel, QLineEdit, QSpinBox, QSlider,
                               QComboBox, QListWidget, QFileDialog, QGroupBox,
                               QColorDialog, QMessageBox, QInputDialog, QSplitter,
                               QScrollArea, QListWidgetItem)
from PySide6.QtCore import Qt, Signal, QPoint, QRect, QSize
from PySide6.QtGui import QPixmap, QImage, QPainter, QColor, QPen, QCursor, QIcon, QBrush
from PIL import Image, ImageOps
import os

from watermark import WatermarkProcessor, ImageExporter
from config_manager import ConfigManager


class DraggableImageLabel(QLabel):
    """可拖拽水印的图片标签"""
    
    watermark_moved = Signal(int, int)  # 水印移动信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.dragging = False
        self.drag_start_pos = QPoint()
        self.watermark_position = QPoint(100, 100)
        self.watermark_rect = QRect()
        self.preview_image = None
        self.scale_factor = 1.0  # 预览图与原图的缩放比例
        self.image_offset = QPoint(0, 0)  # 图片在预览区域中的偏移量
        
    def set_preview_image(self, pixmap):
        """设置预览图片"""
        self.preview_image = pixmap
        self.setPixmap(pixmap)
        
        # 计算图片在标签中的偏移量（因为图片居中显示）
        if pixmap:
            label_width = self.width()
            label_height = self.height()
            pixmap_width = pixmap.width()
            pixmap_height = pixmap.height()
            
            # 计算水平和垂直偏移
            offset_x = max(0, (label_width - pixmap_width) // 2)
            offset_y = max(0, (label_height - pixmap_height) // 2)
            self.image_offset = QPoint(offset_x, offset_y)
        else:
            self.image_offset = QPoint(0, 0)
    
    def set_watermark_rect(self, rect):
        """设置水印矩形区域"""
        self.watermark_rect = rect
    
    def set_watermark_position(self, x, y):
        """设置水印位置"""
        self.watermark_position = QPoint(x, y)
    
    def set_scale_factor(self, factor):
        """设置缩放因子"""
        self.scale_factor = factor
    
    def set_image_offset(self, offset):
        """设置图片偏移量"""
        self.image_offset = offset
    
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            # 检查是否点击在水印区域
            if self.watermark_rect.contains(event.pos()):
                self.dragging = True
                self.drag_start_pos = event.pos() - self.watermark_position
                self.setCursor(QCursor(Qt.ClosedHandCursor))
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.dragging:
            # 拖拽水印 - 计算新位置
            new_pos = event.pos() - self.drag_start_pos
            self.watermark_position = new_pos
            # 发射信号，传递预览坐标（减去偏移量后的图片坐标）
            image_x = new_pos.x() - self.image_offset.x()
            image_y = new_pos.y() - self.image_offset.y()
            self.watermark_moved.emit(image_x, image_y)
        else:
            # 鼠标悬停时检查是否在水印区域
            if self.watermark_rect.contains(event.pos()):
                self.setCursor(QCursor(Qt.OpenHandCursor))
            else:
                self.setCursor(QCursor(Qt.ArrowCursor))
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.LeftButton and self.dragging:
            self.dragging = False
            self.setCursor(QCursor(Qt.OpenHandCursor))
    
    def paintEvent(self, event):
        """绘制事件，添加棋盘格背景以显示透明区域"""
        painter = QPainter(self)
        
        # 绘制棋盘格背景（用于显示透明区域）
        if self.preview_image and self.preview_image.hasAlphaChannel():
            # 棋盘格大小
            checker_size = 10
            
            # 计算图片在标签中的位置和大小
            if self.pixmap():
                pixmap_rect = self.pixmap().rect()
                pixmap_rect.moveCenter(self.rect().center())
                
                # 只在图片区域绘制棋盘格
                painter.setClipRect(pixmap_rect)
                
                # 绘制棋盘格
                light_color = QColor(255, 255, 255)  # 白色
                dark_color = QColor(204, 204, 204)   # 浅灰色
                
                for y in range(pixmap_rect.top(), pixmap_rect.bottom() + 1, checker_size):
                    for x in range(pixmap_rect.left(), pixmap_rect.right() + 1, checker_size):
                        # 交替颜色
                        is_light = ((x - pixmap_rect.left()) // checker_size + 
                                   (y - pixmap_rect.top()) // checker_size) % 2 == 0
                        painter.fillRect(x, y, checker_size, checker_size, 
                                       light_color if is_light else dark_color)
        
        # 调用父类的paintEvent来绘制图片
        super().paintEvent(event)


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("照片水印工具")
        self.setGeometry(100, 100, 1400, 900)
        
        # 启用拖放功能
        self.setAcceptDrops(True)
        
        # 初始化配置管理器
        self.config_manager = ConfigManager()
        self.current_config = self.config_manager.load_last_config()
        
        # 图片列表
        self.image_files = []  # [(file_path, PIL.Image), ...]
        self.current_image_index = -1
        # 每张图片的水印位置（索引 -> [x, y]）
        self.image_watermark_positions = {}
        
        # 水印图片缓存
        self.watermark_image = None
        # 文本水印转换的图片缓存
        self.text_watermark_image = None
        
        # 初始化UI
        self.init_ui()
        
        # 加载配置
        self.load_config_to_ui()
        
        # 设置初始显示状态（默认显示文本水印）
        self.on_watermark_type_changed(0)
        
    def init_ui(self):
        """初始化UI"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        
        # 左侧：图片列表
        left_panel = self.create_left_panel()
        
        # 中间：预览区域
        center_panel = self.create_center_panel()
        
        # 右侧：参数设置
        right_panel = self.create_right_panel()
        
        # 使用分割器
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(center_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 1)  # 左侧图片列表
        splitter.setStretchFactor(1, 2)  # 中间预览区域（缩小）
        splitter.setStretchFactor(2, 2)  # 右侧功能区（扩大）
        
        main_layout.addWidget(splitter)
    
    def create_left_panel(self):
        """创建左侧面板（图片列表）"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 标题
        title = QLabel("图片列表")
        title.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(title)
        
        # 图片列表
        self.image_list = QListWidget()
        self.image_list.setIconSize(QSize(80, 80))  # 设置缩略图大小
        self.image_list.setResizeMode(QListWidget.Adjust)
        self.image_list.currentRowChanged.connect(self.on_image_selected)
        layout.addWidget(self.image_list)
        
        # 按钮组
        btn_layout = QVBoxLayout()
        
        import_btn = QPushButton("导入图片")
        import_btn.clicked.connect(self.import_images)
        btn_layout.addWidget(import_btn)
        
        import_folder_btn = QPushButton("导入文件夹")
        import_folder_btn.clicked.connect(self.import_folder)
        btn_layout.addWidget(import_folder_btn)
        
        remove_btn = QPushButton("删除选中")
        remove_btn.clicked.connect(self.remove_selected_image)
        btn_layout.addWidget(remove_btn)
        
        clear_btn = QPushButton("清空列表")
        clear_btn.clicked.connect(self.clear_images)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        return panel
    
    def create_center_panel(self):
        """创建中间面板（预览区域）"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 标题
        title = QLabel("预览区域（可拖拽水印）")
        title.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(title)
        
        # 滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setAlignment(Qt.AlignCenter)
        
        # 预览标签（可拖拽）
        self.preview_label = DraggableImageLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(600, 500)
        self.preview_label.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")
        self.preview_label.setText("请导入图片")
        self.preview_label.watermark_moved.connect(self.on_watermark_dragged)
        
        scroll_area.setWidget(self.preview_label)
        layout.addWidget(scroll_area)
        
        return panel
    
    def create_right_panel(self):
        """创建右侧面板（参数设置）"""
        panel = QWidget()
        main_layout = QVBoxLayout(panel)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        layout = QVBoxLayout(scroll_widget)
        
        # 水印类型
        type_group = QGroupBox("水印类型")
        type_layout = QVBoxLayout()
        self.watermark_type_combo = QComboBox()
        self.watermark_type_combo.addItems(["文本水印", "图片水印"])
        self.watermark_type_combo.currentIndexChanged.connect(self.on_watermark_type_changed)
        type_layout.addWidget(self.watermark_type_combo)
        type_group.setLayout(type_layout)
        layout.addWidget(type_group)
        
        # 文本水印设置
        self.text_group = QGroupBox("文本设置")
        text_layout = QVBoxLayout()
        
        text_layout.addWidget(QLabel("文本内容:"))
        self.text_input = QLineEdit()
        self.text_input.textChanged.connect(self.on_text_params_changed)
        text_layout.addWidget(self.text_input)
        
        text_layout.addWidget(QLabel("字体大小:"))
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(10, 200)
        self.font_size_spin.setValue(48)
        self.font_size_spin.valueChanged.connect(self.on_text_params_changed)
        text_layout.addWidget(self.font_size_spin)
        
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("颜色:"))
        self.color_btn = QPushButton()
        self.color_btn.setFixedSize(50, 30)
        self.color_btn.clicked.connect(self.choose_color)
        self.update_color_button()
        color_layout.addWidget(self.color_btn)
        color_layout.addStretch()
        text_layout.addLayout(color_layout)
        
        self.text_group.setLayout(text_layout)
        layout.addWidget(self.text_group)
        
        # 图片水印设置
        self.image_group = QGroupBox("图片水印设置")
        image_layout = QVBoxLayout()
        
        image_btn_layout = QHBoxLayout()
        self.watermark_image_btn = QPushButton("选择水印图片")
        self.watermark_image_btn.clicked.connect(self.choose_watermark_image)
        image_btn_layout.addWidget(self.watermark_image_btn)
        
        clear_watermark_btn = QPushButton("清除水印")
        clear_watermark_btn.clicked.connect(self.clear_watermark_image)
        image_btn_layout.addWidget(clear_watermark_btn)
        
        image_layout.addLayout(image_btn_layout)
        
        self.watermark_image_label = QLabel("未选择")
        self.watermark_image_label.setWordWrap(True)
        image_layout.addWidget(self.watermark_image_label)
        
        image_layout.addWidget(QLabel("缩放:"))
        scale_layout = QHBoxLayout()
        self.scale_slider = QSlider(Qt.Horizontal)
        self.scale_slider.setRange(10, 200)
        self.scale_slider.setValue(100)
        self.scale_slider.valueChanged.connect(self.update_preview)
        self.scale_value_label = QLabel("100%")
        self.scale_slider.valueChanged.connect(lambda v: self.scale_value_label.setText(f"{v}%"))
        scale_layout.addWidget(self.scale_slider)
        scale_layout.addWidget(self.scale_value_label)
        image_layout.addLayout(scale_layout)
        
        self.image_group.setLayout(image_layout)
        layout.addWidget(self.image_group)
        
        # 通用设置
        common_group = QGroupBox("通用设置")
        common_layout = QVBoxLayout()
        
        common_layout.addWidget(QLabel("透明度:"))
        opacity_layout = QHBoxLayout()
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(80)
        self.opacity_slider.valueChanged.connect(self.update_preview)
        self.opacity_value_label = QLabel("80%")
        self.opacity_slider.valueChanged.connect(lambda v: self.opacity_value_label.setText(f"{v}%"))
        opacity_layout.addWidget(self.opacity_slider)
        opacity_layout.addWidget(self.opacity_value_label)
        common_layout.addLayout(opacity_layout)
        
        common_layout.addWidget(QLabel("旋转角度:"))
        rotation_layout = QHBoxLayout()
        self.rotation_slider = QSlider(Qt.Horizontal)
        self.rotation_slider.setRange(-180, 180)
        self.rotation_slider.setValue(0)
        self.rotation_slider.valueChanged.connect(self.update_preview)
        self.rotation_value_label = QLabel("0°")
        self.rotation_slider.valueChanged.connect(lambda v: self.rotation_value_label.setText(f"{v}°"))
        rotation_layout.addWidget(self.rotation_slider)
        rotation_layout.addWidget(self.rotation_value_label)
        common_layout.addLayout(rotation_layout)
        
        common_layout.addWidget(QLabel("预设位置:"))
        self.preset_position_combo = QComboBox()
        self.preset_position_combo.addItems([
            "左上", "上中", "右上",
            "左中", "正中", "右中",
            "左下", "下中", "右下"
        ])
        self.preset_position_combo.setCurrentIndex(8)  # 默认右下
        self.preset_position_combo.currentIndexChanged.connect(self.apply_preset_position)
        common_layout.addWidget(self.preset_position_combo)
        
        common_group.setLayout(common_layout)
        layout.addWidget(common_group)
        
        # 导出设置
        export_group = QGroupBox("导出设置")
        export_layout = QVBoxLayout()
        
        export_layout.addWidget(QLabel("输出格式:"))
        self.output_format_combo = QComboBox()
        self.output_format_combo.addItems(["PNG", "JPEG"])
        export_layout.addWidget(self.output_format_combo)
        
        export_layout.addWidget(QLabel("JPEG质量:"))
        quality_layout = QHBoxLayout()
        self.jpeg_quality_slider = QSlider(Qt.Horizontal)
        self.jpeg_quality_slider.setRange(0, 100)
        self.jpeg_quality_slider.setValue(95)
        self.jpeg_quality_value_label = QLabel("95")
        self.jpeg_quality_slider.valueChanged.connect(
            lambda v: self.jpeg_quality_value_label.setText(str(v))
        )
        quality_layout.addWidget(self.jpeg_quality_slider)
        quality_layout.addWidget(self.jpeg_quality_value_label)
        export_layout.addLayout(quality_layout)
        
        # 输出文件夹
        export_layout.addWidget(QLabel("输出文件夹:"))
        folder_layout = QHBoxLayout()
        self.output_folder_input = QLineEdit()
        self.output_folder_input.setPlaceholderText("请选择输出文件夹")
        self.output_folder_input.setReadOnly(True)
        folder_layout.addWidget(self.output_folder_input)
        
        choose_folder_btn = QPushButton("浏览...")
        choose_folder_btn.setFixedWidth(80)
        choose_folder_btn.clicked.connect(self.choose_output_folder)
        folder_layout.addWidget(choose_folder_btn)
        export_layout.addLayout(folder_layout)
        
        # 文件命名规则
        export_layout.addWidget(QLabel("文件命名规则:"))
        naming_layout = QHBoxLayout()
        self.naming_rule_combo = QComboBox()
        self.naming_rule_combo.addItems(["保留原文件名", "添加前缀", "添加后缀"])
        self.naming_rule_combo.setCurrentIndex(2)  # 默认选择添加后缀
        self.naming_rule_combo.currentIndexChanged.connect(self.on_naming_rule_changed)
        naming_layout.addWidget(self.naming_rule_combo)
        
        self.naming_input = QLineEdit()
        self.naming_input.setText("_watermarked")
        self.naming_input.setPlaceholderText("输入前缀或后缀")
        naming_layout.addWidget(self.naming_input)
        export_layout.addLayout(naming_layout)
        
        # 默认禁止导出到原文件夹
        self.prevent_overwrite = True
        
        export_group.setLayout(export_layout)
        layout.addWidget(export_group)
        
        # 模板管理
        template_group = QGroupBox("模板管理")
        template_layout = QVBoxLayout()
        
        template_btn_layout1 = QHBoxLayout()
        save_template_btn = QPushButton("保存模板")
        save_template_btn.clicked.connect(self.save_template)
        template_btn_layout1.addWidget(save_template_btn)
        
        load_template_btn = QPushButton("加载模板")
        load_template_btn.clicked.connect(self.load_template)
        template_btn_layout1.addWidget(load_template_btn)
        template_layout.addLayout(template_btn_layout1)
        
        delete_template_btn = QPushButton("删除模板")
        delete_template_btn.clicked.connect(self.delete_template)
        template_layout.addWidget(delete_template_btn)
        
        template_group.setLayout(template_layout)
        layout.addWidget(template_group)
        
        # 导出按钮
        # 导出按钮
        export_current_btn = QPushButton("导出当前图片")
        export_current_btn.setStyleSheet("font-size: 14px; padding: 8px;")
        export_current_btn.clicked.connect(self.export_current_image)
        layout.addWidget(export_current_btn)
        
        export_btn = QPushButton("批量导出")
        export_btn.setStyleSheet("font-size: 14px; font-weight: bold; padding: 10px;")
        export_btn.clicked.connect(self.export_images)
        layout.addWidget(export_btn)
        
        layout.addStretch()
        scroll.setWidget(scroll_widget)
        main_layout.addWidget(scroll)
        
        return panel
    
    def on_watermark_type_changed(self, index):
        """水印类型改变"""
        if index == 0:  # 文本水印
            self.text_group.setVisible(True)
            self.image_group.setVisible(False)
            self.current_config['watermark_type'] = 'text'
        else:  # 图片水印
            self.text_group.setVisible(False)
            self.image_group.setVisible(True)
            self.current_config['watermark_type'] = 'image'
        
        # 只在已有图片时更新预览
        if self.current_image_index >= 0:
            self.update_preview()
    
    def on_naming_rule_changed(self, index):
        """文件命名规则改变"""
        if index == 0:  # 保留原文件名
            self.naming_input.setEnabled(False)
            self.naming_input.setPlaceholderText("保留原文件名")
        elif index == 1:  # 添加前缀
            self.naming_input.setEnabled(True)
            self.naming_input.setPlaceholderText("输入前缀")
        else:  # 添加后缀
            self.naming_input.setEnabled(True)
            self.naming_input.setPlaceholderText("输入后缀")
    
    def choose_output_folder(self):
        """选择输出文件夹"""
        folder = QFileDialog.getExistingDirectory(self, "选择输出文件夹")
        if folder:
            # 检查是否与原文件夹相同
            if self.prevent_overwrite and self.image_files:
                source_dirs = set(os.path.dirname(f[0]) for f in self.image_files)
                if folder in source_dirs:
                    QMessageBox.warning(self, "警告", "为防止覆盖原图，不能导出到原文件夹！")
                    return
            
            self.output_folder_input.setText(folder)
    
    def choose_color(self):
        """选择颜色"""
        color = QColorDialog.getColor()
        if color.isValid():
            self.current_config['color'] = [color.red(), color.green(), color.blue(), color.alpha()]
            self.update_color_button()
            self.on_text_params_changed()
    
    def update_color_button(self):
        """更新颜色按钮显示"""
        color = self.current_config['color']
        self.color_btn.setStyleSheet(
            f"background-color: rgba({color[0]}, {color[1]}, {color[2]}, {color[3]});"
        )
    
    def choose_watermark_image(self):
        """选择水印图片"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择水印图片", "", "图片文件 (*.png *.jpg *.jpeg *.bmp)"
        )
        if file_path:
            try:
                self.watermark_image = Image.open(file_path)
                # 根据 EXIF 信息自动旋转图片，修复方向问题
                self.watermark_image = ImageOps.exif_transpose(self.watermark_image)
                if self.watermark_image is None:
                    # 如果 exif_transpose 返回 None，尝试直接使用原图
                    self.watermark_image = Image.open(file_path)
                self.watermark_image.load()  # 立即加载图片数据
                self.current_config['watermark_image_path'] = file_path
                self.watermark_image_label.setText(os.path.basename(file_path))
                self.update_preview()
            except Exception as e:
                QMessageBox.warning(self, "错误", f"无法加载水印图片: {e}")
    
    def clear_watermark_image(self):
        """清除图片水印"""
        self.watermark_image = None
        self.current_config['watermark_image_path'] = ''
        self.watermark_image_label.setText("未选择")
        self.update_preview()
    
    def import_images(self):
        """导入图片"""
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择图片", "", "图片文件 (*.png *.jpg *.jpeg *.bmp *.tiff *.tif)"
        )
        if file_paths:
            self.add_images(file_paths)
    
    def import_folder(self):
        """导入文件夹"""
        folder_path = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if folder_path:
            # 询问是否递归导入
            reply = QMessageBox.question(
                self, 
                "导入方式", 
                "是否递归导入所有子文件夹中的图片？\n\n"
                "点击\"是\"：导入当前文件夹及所有子文件夹\n"
                "点击\"否\"：仅导入当前文件夹",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            
            file_paths = []
            if reply == QMessageBox.Yes:
                # 递归导入
                for root, dirs, files in os.walk(folder_path):
                    for file in files:
                        if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif')):
                            file_paths.append(os.path.join(root, file))
            else:
                # 仅导入当前文件夹
                for file in os.listdir(folder_path):
                    file_path = os.path.join(folder_path, file)
                    if os.path.isfile(file_path) and file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif')):
                        file_paths.append(file_path)
            
            if file_paths:
                self.add_images(file_paths)
            else:
                QMessageBox.information(self, "提示", "文件夹中没有找到图片文件")
    
    def add_images(self, file_paths):
        """添加图片到列表"""
        for file_path in file_paths:
            try:
                img = Image.open(file_path)
                # 根据 EXIF 信息自动旋转图片，修复方向问题
                img = ImageOps.exif_transpose(img)
                if img is None:
                    # 如果 exif_transpose 返回 None，尝试直接使用原图
                    img = Image.open(file_path)
                img.load()  # 立即加载图片数据，避免懒加载导致的问题
                new_index = len(self.image_files)
                self.image_files.append((file_path, img))
                
                # 为新图片设置默认水印位置（左上角）
                watermark_size = self.get_watermark_size()
                if watermark_size:
                    # 计算左上角位置
                    margin = 20
                    default_x = margin + watermark_size[0] // 2
                    default_y = margin + watermark_size[1] // 2
                else:
                    # 如果没有水印，使用默认位置
                    default_x = 100
                    default_y = 100
                
                self.image_watermark_positions[new_index] = [default_x, default_y]
                
                # 创建缩略图
                thumbnail = img.copy()
                thumbnail.thumbnail((80, 80), Image.Resampling.LANCZOS)
                
                # 转换为QPixmap
                pixmap = self.pil_to_qpixmap(thumbnail)
                
                # 创建列表项并设置图标
                item = QListWidgetItem(QIcon(pixmap), os.path.basename(file_path))
                self.image_list.addItem(item)
            except Exception as e:
                print(f"无法加载图片 {file_path}: {e}")
        
        # 自动选择第一张图片
        if self.current_image_index == -1 and len(self.image_files) > 0:
            self.image_list.setCurrentRow(0)
    
    def remove_selected_image(self):
        """删除选中的图片"""
        current_row = self.image_list.currentRow()
        if current_row >= 0:
            # 删除图片文件和列表项
            self.image_files.pop(current_row)
            self.image_list.takeItem(current_row)
            
            # 重新构建水印位置字典（索引变化）
            new_positions = {}
            for idx in range(len(self.image_files)):
                if idx < current_row:
                    # 删除位置之前的保持不变
                    new_positions[idx] = self.image_watermark_positions.get(idx, [100, 100])
                else:
                    # 删除位置之后的索引前移
                    new_positions[idx] = self.image_watermark_positions.get(idx + 1, [100, 100])
            self.image_watermark_positions = new_positions
            
            # 更新索引
            if len(self.image_files) == 0:
                self.current_image_index = -1
                self.preview_label.clear()
                self.preview_label.setText("请导入图片")
            elif current_row >= len(self.image_files):
                # 如果删除的是最后一张，选中新的最后一张
                self.image_list.setCurrentRow(len(self.image_files) - 1)
            else:
                # 选中下一张
                self.image_list.setCurrentRow(current_row)
    
    def clear_images(self):
        """清空图片列表"""
        self.image_files.clear()
        self.image_list.clear()
        self.image_watermark_positions.clear()
        self.current_image_index = -1
        self.preview_label.clear()
        self.preview_label.setText("请导入图片")
    
    def on_image_selected(self, index):
        """图片选择改变"""
        if index >= 0 and index < len(self.image_files):
            # 保存当前图片的水印位置
            if self.current_image_index >= 0:
                self.image_watermark_positions[self.current_image_index] = self.current_config['position'].copy()
            
            # 切换到新图片
            self.current_image_index = index
            
            # 加载新图片的水印位置
            if index in self.image_watermark_positions:
                self.current_config['position'] = self.image_watermark_positions[index].copy()
            else:
                # 如果没有保存的位置，使用左上角默认位置
                watermark_size = self.get_watermark_size()
                base_image = self.image_files[index][1]
                if watermark_size:
                    margin = 20
                    default_x = margin + watermark_size[0] // 2
                    default_y = margin + watermark_size[1] // 2
                else:
                    default_x = 100
                    default_y = 100
                self.current_config['position'] = [default_x, default_y]
                self.image_watermark_positions[index] = [default_x, default_y]
            
            self.update_preview()
    
    def apply_preset_position(self):
        """应用预设位置"""
        if self.current_image_index < 0:
            return
        
        position_map = {
            0: 'top-left', 1: 'top-center', 2: 'top-right',
            3: 'middle-left', 4: 'middle-center', 5: 'middle-right',
            6: 'bottom-left', 7: 'bottom-center', 8: 'bottom-right'
        }
        
        position_name = position_map[self.preset_position_combo.currentIndex()]
        self.current_config['preset_position'] = position_name
        
        # 计算预设位置
        base_image = self.image_files[self.current_image_index][1]
        watermark_size = self.get_watermark_size()
        
        if watermark_size:
            position = WatermarkProcessor.get_preset_position(
                base_image.width, base_image.height,
                watermark_size[0], watermark_size[1],
                position_name
            )
            self.current_config['position'] = list(position)
            self.update_preview()
    
    def on_text_params_changed(self):
        """文本参数改变时，重新生成文本水印图片"""
        text = self.text_input.text()
        if not text:
            self.text_watermark_image = None
        else:
            # 将文本转换为图片
            self.text_watermark_image = WatermarkProcessor.text_to_image(
                text,
                self.font_size_spin.value(),
                tuple(self.current_config['color'])
            )
        # 更新预览
        self.update_preview()
    
    def get_watermark_size(self):
        """获取水印尺寸（考虑旋转后的尺寸）"""
        import math
        
        rotation = self.rotation_slider.value()
        
        if self.current_config['watermark_type'] == 'text':
            # 使用缓存的文本水印图片
            if self.text_watermark_image:
                width = self.text_watermark_image.width
                height = self.text_watermark_image.height
            else:
                return None
        else:
            # 图片水印
            if self.watermark_image:
                scale = self.scale_slider.value() / 100.0
                width = int(self.watermark_image.width * scale)
                height = int(self.watermark_image.height * scale)
            else:
                return None
        
        # 计算旋转后的边界框尺寸
        if rotation != 0:
            # 转换为弧度
            angle_rad = math.radians(abs(rotation))
            # 旋转后的宽高
            rotated_width = abs(width * math.cos(angle_rad)) + abs(height * math.sin(angle_rad))
            rotated_height = abs(width * math.sin(angle_rad)) + abs(height * math.cos(angle_rad))
            return (int(rotated_width), int(rotated_height))
        
        return (width, height)
    
    def on_watermark_dragged(self, x, y):
        """水印拖拽事件"""
        if self.current_image_index < 0:
            return
        
        # 获取缩放因子，将预览坐标转换为原始图片坐标
        scale_factor = self.preview_label.scale_factor
        if scale_factor > 0:
            original_x = int(x / scale_factor)
            original_y = int(y / scale_factor)
            self.current_config['position'] = [original_x, original_y]
            # 保存当前图片的水印位置
            self.image_watermark_positions[self.current_image_index] = [original_x, original_y]
            # 更新预览，但不重新计算水印位置
            self.update_preview(keep_drag_position=True)
    
    def pil_to_qpixmap(self, pil_image):
        """将 PIL Image 正确转换为 QPixmap，支持透明通道"""
        try:
            # 处理不同的颜色模式
            if pil_image.mode == 'RGBA':
                # RGBA 模式：直接使用 RGBA 格式，保留透明通道
                data = pil_image.tobytes("raw", "RGBA")
                qimage = QImage(data, pil_image.width, pil_image.height, QImage.Format_RGBA8888)
                return QPixmap.fromImage(qimage)
            elif pil_image.mode == 'LA':
                # LA 模式（灰度+透明）：转换为 RGBA
                img_rgba = pil_image.convert('RGBA')
                data = img_rgba.tobytes("raw", "RGBA")
                qimage = QImage(data, img_rgba.width, img_rgba.height, QImage.Format_RGBA8888)
                return QPixmap.fromImage(qimage)
            elif pil_image.mode in ('L', 'P', '1'):
                # 灰度或调色板模式：转换为 RGB
                img_rgb = pil_image.convert('RGB')
                data = img_rgb.tobytes("raw", "RGB")
                qimage = QImage(data, img_rgb.width, img_rgb.height, QImage.Format_RGB888)
                return QPixmap.fromImage(qimage)
            elif pil_image.mode == 'RGB':
                # RGB 模式：直接使用
                data = pil_image.tobytes("raw", "RGB")
                qimage = QImage(data, pil_image.width, pil_image.height, QImage.Format_RGB888)
                return QPixmap.fromImage(qimage)
            else:
                # 其他模式：尝试转换为 RGB
                img_rgb = pil_image.convert('RGB')
                data = img_rgb.tobytes("raw", "RGB")
                qimage = QImage(data, img_rgb.width, img_rgb.height, QImage.Format_RGB888)
                return QPixmap.fromImage(qimage)
        except Exception as e:
            print(f"图片转换错误: {e}")
            import traceback
            traceback.print_exc()
            # 返回空白图片作为fallback
            return QPixmap(100, 100)
    
    def update_preview(self, keep_drag_position=False):
        """更新预览"""
        if self.current_image_index < 0 or self.current_image_index >= len(self.image_files):
            return
        
        file_path, base_image = self.image_files[self.current_image_index]
        
        try:
            # 应用水印 - 统一使用图片水印方法
            if self.current_config['watermark_type'] == 'text':
                # 文本水印：使用缓存的文本图片
                if self.text_watermark_image:
                    result = WatermarkProcessor.apply_image_watermark(
                        base_image,
                        self.text_watermark_image,
                        tuple(self.current_config['position']),
                        self.opacity_slider.value(),
                        self.rotation_slider.value(),
                        scale=1.0  # 文本水印不需要额外缩放
                    )
                else:
                    result = base_image.copy()
            else:  # 图片水印
                if self.watermark_image:
                    result = WatermarkProcessor.apply_image_watermark(
                        base_image,
                        self.watermark_image,
                        tuple(self.current_config['position']),
                        self.opacity_slider.value(),
                        self.rotation_slider.value(),
                        self.scale_slider.value() / 100.0
                    )
                else:
                    result = base_image.copy()
            
            # 转换为QPixmap显示
            pixmap = self.pil_to_qpixmap(result)
            
            # 缩放以适应预览区域
            max_width = 1200
            max_height = 800
            if pixmap.width() > max_width or pixmap.height() > max_height:
                pixmap = pixmap.scaled(max_width, max_height, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            
            self.preview_label.set_preview_image(pixmap)
            
            # 计算缩放因子
            scale_factor = pixmap.width() / result.width
            self.preview_label.set_scale_factor(scale_factor)
            
            # 计算图片在预览区域中的偏移量
            label_width = self.preview_label.width()
            label_height = self.preview_label.height()
            pixmap_width = pixmap.width()
            pixmap_height = pixmap.height()
            offset_x = max(0, (label_width - pixmap_width) // 2)
            offset_y = max(0, (label_height - pixmap_height) // 2)
            self.preview_label.set_image_offset(QPoint(offset_x, offset_y))
            
            # 计算水印区域（用于拖拽检测）
            watermark_size = self.get_watermark_size()
            if watermark_size:
                scaled_x = int(self.current_config['position'][0] * scale_factor)
                scaled_y = int(self.current_config['position'][1] * scale_factor)
                scaled_w = int(watermark_size[0] * scale_factor)
                scaled_h = int(watermark_size[1] * scale_factor)
                
                # 增加一些边距，确保整个水印区域都可以拖拽
                padding = 10
                # 加上图片偏移量，使拖拽区域和显示的水印位置匹配
                self.preview_label.set_watermark_rect(
                    QRect(offset_x + scaled_x - scaled_w // 2 - padding, 
                          offset_y + scaled_y - scaled_h // 2 - padding, 
                          scaled_w + padding * 2, 
                          scaled_h + padding * 2)
                )
                # 只在非拖拽状态下更新水印位置
                if not keep_drag_position:
                    self.preview_label.set_watermark_position(offset_x + scaled_x, offset_y + scaled_y)
            
        except Exception as e:
            print(f"预览失败: {e}")
    
    def export_images(self):
        """批量导出图片"""
        if not self.image_files:
            QMessageBox.warning(self, "警告", "没有图片可导出")
            return
        
        # 检查是否设置了输出文件夹
        output_dir = self.output_folder_input.text()
        if not output_dir:
            QMessageBox.warning(self, "警告", "请先选择输出文件夹")
            return
        
        # 再次检查是否与原文件夹相同
        source_dirs = set(os.path.dirname(f[0]) for f in self.image_files)
        if output_dir in source_dirs:
            QMessageBox.warning(self, "警告", "为防止覆盖原图，不能导出到原文件夹！")
            return
        
        # 获取导出参数
        output_format = self.output_format_combo.currentText()
        jpeg_quality = self.jpeg_quality_slider.value()
        naming_rule = self.naming_rule_combo.currentIndex()
        naming_text = self.naming_input.text()
        
        success_count = 0
        for idx, (file_path, base_image) in enumerate(self.image_files):
            try:
                # 获取该图片的水印位置
                if idx in self.image_watermark_positions:
                    watermark_position = self.image_watermark_positions[idx]
                else:
                    # 如果没有保存的位置，使用左上角
                    watermark_size = self.get_watermark_size()
                    if watermark_size:
                        margin = 20
                        watermark_position = [margin + watermark_size[0] // 2, 
                                            margin + watermark_size[1] // 2]
                    else:
                        watermark_position = [100, 100]
                
                # 应用水印 - 统一使用图片水印方法
                if self.current_config['watermark_type'] == 'text':
                    # 文本水印：使用缓存的文本图片
                    if self.text_watermark_image:
                        result = WatermarkProcessor.apply_image_watermark(
                            base_image,
                            self.text_watermark_image,
                            tuple(watermark_position),
                            self.opacity_slider.value(),
                            self.rotation_slider.value(),
                            scale=1.0
                        )
                    else:
                        result = base_image.copy()
                else:
                    # 图片水印
                    if self.watermark_image:
                        result = WatermarkProcessor.apply_image_watermark(
                            base_image,
                            self.watermark_image,
                            tuple(watermark_position),
                            self.opacity_slider.value(),
                            self.rotation_slider.value(),
                            self.scale_slider.value() / 100.0
                        )
                    else:
                        result = base_image.copy()
                
                # 生成输出文件名
                filename = os.path.basename(file_path)
                name, ext = os.path.splitext(filename)
                
                # 根据命名规则生成新文件名
                if naming_rule == 0:  # 保留原文件名
                    new_filename = f"{name}.{output_format.lower()}"
                elif naming_rule == 1:  # 添加前缀
                    new_filename = f"{naming_text}{name}.{output_format.lower()}"
                else:  # 添加后缀
                    new_filename = f"{name}{naming_text}.{output_format.lower()}"
                
                output_path = os.path.join(output_dir, new_filename)
                
                # 导出
                if ImageExporter.export_image(result, output_path, output_format, jpeg_quality):
                    success_count += 1
                
            except Exception as e:
                print(f"导出失败 {file_path}: {e}")
        
        QMessageBox.information(self, "完成", f"成功导出 {success_count}/{len(self.image_files)} 张图片")
    
    def export_current_image(self):
        """导出当前图片"""
        if self.current_image_index < 0:
            QMessageBox.warning(self, "警告", "请先选择一张图片")
            return
        
        # 检查是否设置了输出文件夹
        output_dir = self.output_folder_input.text()
        if not output_dir:
            QMessageBox.warning(self, "警告", "请先选择输出文件夹")
            return
        
        file_path, base_image = self.image_files[self.current_image_index]
        
        # 检查是否与原文件夹相同
        source_dir = os.path.dirname(file_path)
        if output_dir == source_dir:
            QMessageBox.warning(self, "警告", "为防止覆盖原图，不能导出到原文件夹！")
            return
        
        # 获取当前图片的水印位置
        if self.current_image_index in self.image_watermark_positions:
            watermark_position = self.image_watermark_positions[self.current_image_index]
        else:
            watermark_position = self.current_config['position']
        
        # 生成输出文件名
        output_format = self.output_format_combo.currentText()
        filename = os.path.basename(file_path)
        name, ext = os.path.splitext(filename)
        naming_rule = self.naming_rule_combo.currentIndex()
        naming_text = self.naming_input.text()
        
        if naming_rule == 0:  # 保留原文件名
            new_filename = f"{name}.{output_format.lower()}"
        elif naming_rule == 1:  # 添加前缀
            new_filename = f"{naming_text}{name}.{output_format.lower()}"
        else:  # 添加后缀
            new_filename = f"{name}{naming_text}.{output_format.lower()}"
        
        # 生成完整输出路径
        save_path = os.path.join(output_dir, new_filename)
        
        try:
            # 应用水印 - 统一使用图片水印方法
            if self.current_config['watermark_type'] == 'text':
                # 文本水印：使用缓存的文本图片
                if self.text_watermark_image:
                    result = WatermarkProcessor.apply_image_watermark(
                        base_image,
                        self.text_watermark_image,
                        tuple(watermark_position),
                        self.opacity_slider.value(),
                        self.rotation_slider.value(),
                        scale=1.0
                    )
                else:
                    result = base_image.copy()
            else:
                # 图片水印
                if self.watermark_image:
                    result = WatermarkProcessor.apply_image_watermark(
                        base_image,
                        self.watermark_image,
                        tuple(watermark_position),
                        self.opacity_slider.value(),
                        self.rotation_slider.value(),
                        self.scale_slider.value() / 100.0
                    )
                else:
                    result = base_image.copy()
            
            # 导出
            jpeg_quality = self.jpeg_quality_slider.value()
            if ImageExporter.export_image(result, save_path, output_format, jpeg_quality):
                QMessageBox.information(self, "成功", f"图片已保存到：\n{save_path}")
            else:
                QMessageBox.warning(self, "错误", "导出失败")
                
        except Exception as e:
            QMessageBox.warning(self, "错误", f"导出失败: {e}")
    
    def save_template(self):
        """保存模板"""
        template_name, ok = QInputDialog.getText(self, "保存模板", "输入模板名称:")
        if ok and template_name:
            config = self.get_current_config()
            if self.config_manager.save_template(template_name, config):
                QMessageBox.information(self, "成功", "模板保存成功")
            else:
                QMessageBox.warning(self, "错误", "模板保存失败")
    
    def load_template(self):
        """加载模板"""
        templates = self.config_manager.list_templates()
        if not templates:
            QMessageBox.information(self, "提示", "没有保存的模板")
            return
        
        template_name, ok = QInputDialog.getItem(
            self, "加载模板", "选择模板:", templates, 0, False
        )
        if ok and template_name:
            config = self.config_manager.load_template(template_name)
            if config:
                # 如果有相对位置，根据当前图片尺寸计算绝对位置
                if 'position_ratio' in config and self.current_image_index >= 0:
                    base_image = self.image_files[self.current_image_index][1]
                    config['position'] = self.ratio_to_position(
                        config['position_ratio'],
                        base_image.width,
                        base_image.height
                    )
                elif 'position' not in config:
                    config['position'] = [100, 100]  # 默认位置
                
                self.current_config = config
                self.load_config_to_ui()
                self.update_preview()
                QMessageBox.information(self, "成功", "模板加载成功")
            else:
                QMessageBox.warning(self, "错误", "模板加载失败")
    
    def delete_template(self):
        """删除模板"""
        templates = self.config_manager.list_templates()
        if not templates:
            QMessageBox.information(self, "提示", "没有保存的模板")
            return
        
        template_name, ok = QInputDialog.getItem(
            self, "删除模板", "选择要删除的模板:", templates, 0, False
        )
        if ok and template_name:
            reply = QMessageBox.question(
                self, "确认", f"确定要删除模板 '{template_name}' 吗?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                if self.config_manager.delete_template(template_name):
                    QMessageBox.information(self, "成功", "模板删除成功")
                else:
                    QMessageBox.warning(self, "错误", "模板删除失败")
    
    def position_to_ratio(self, position, image_width, image_height):
        """将绝对位置转换为相对比例"""
        if image_width > 0 and image_height > 0:
            x_ratio = position[0] / image_width
            y_ratio = position[1] / image_height
            return [x_ratio, y_ratio]
        return [0.5, 0.5]  # 默认中心位置
    
    def ratio_to_position(self, ratio, image_width, image_height):
        """将相对比例转换为绝对位置"""
        x = int(ratio[0] * image_width)
        y = int(ratio[1] * image_height)
        return [x, y]
    
    def get_current_config(self):
        """获取当前配置"""
        # 计算水印位置比例
        position_ratio = [0.5, 0.5]  # 默认中心
        if self.current_image_index >= 0 and self.current_image_index < len(self.image_files):
            base_image = self.image_files[self.current_image_index][1]
            position_ratio = self.position_to_ratio(
                self.current_config['position'],
                base_image.width,
                base_image.height
            )
        
        config = {
            'watermark_type': self.current_config['watermark_type'],
            'text': self.text_input.text(),
            'font_size': self.font_size_spin.value(),
            'color': self.current_config['color'],
            'opacity': self.opacity_slider.value(),
            'rotation': self.rotation_slider.value(),
            'position_ratio': position_ratio,  # 保存比例而不是绝对位置
            'preset_position': self.current_config['preset_position'],
            'watermark_image_path': self.current_config.get('watermark_image_path', ''),
            'scale': self.scale_slider.value() / 100.0,
            'output_format': self.output_format_combo.currentText(),
            'jpeg_quality': self.jpeg_quality_slider.value(),
            'output_folder': self.output_folder_input.text(),
            'naming_rule': self.naming_rule_combo.currentIndex(),
            'naming_text': self.naming_input.text(),
        }
        return config
    
    def load_config_to_ui(self):
        """将配置加载到UI"""
        # 如果有相对位置，根据当前图片计算绝对位置
        if 'position_ratio' in self.current_config and self.current_image_index >= 0:
            base_image = self.image_files[self.current_image_index][1]
            self.current_config['position'] = self.ratio_to_position(
                self.current_config['position_ratio'],
                base_image.width,
                base_image.height
            )
        elif 'position' not in self.current_config:
            self.current_config['position'] = [100, 100]
        
        # 水印类型
        if self.current_config['watermark_type'] == 'text':
            self.watermark_type_combo.setCurrentIndex(0)
        else:
            self.watermark_type_combo.setCurrentIndex(1)
        
        # 文本设置
        self.text_input.setText(self.current_config.get('text', '水印文本'))
        self.font_size_spin.setValue(self.current_config.get('font_size', 48))
        self.update_color_button()
        # 生成文本水印图片
        self.on_text_params_changed()
        
        # 图片水印
        watermark_path = self.current_config.get('watermark_image_path', '')
        if watermark_path and os.path.exists(watermark_path):
            try:
                self.watermark_image = Image.open(watermark_path)
                # 根据 EXIF 信息自动旋转图片，修复方向问题
                self.watermark_image = ImageOps.exif_transpose(self.watermark_image)
                if self.watermark_image is None:
                    # 如果 exif_transpose 返回 None，尝试直接使用原图
                    self.watermark_image = Image.open(watermark_path)
                self.watermark_image.load()  # 立即加载图片数据
                self.watermark_image_label.setText(os.path.basename(watermark_path))
            except:
                pass
        
        # 通用设置
        self.opacity_slider.setValue(self.current_config.get('opacity', 80))
        self.rotation_slider.setValue(self.current_config.get('rotation', 0))
        self.scale_slider.setValue(int(self.current_config.get('scale', 1.0) * 100))
        
        # 导出设置
        self.output_format_combo.setCurrentText(self.current_config.get('output_format', 'PNG'))
        self.jpeg_quality_slider.setValue(self.current_config.get('jpeg_quality', 95))
        self.output_folder_input.setText(self.current_config.get('output_folder', ''))
        self.naming_rule_combo.setCurrentIndex(self.current_config.get('naming_rule', 2))
        self.naming_input.setText(self.current_config.get('naming_text', '_watermarked'))
        self.on_naming_rule_changed(self.naming_rule_combo.currentIndex())
    
    def closeEvent(self, event):
        """关闭事件"""
        # 保存当前配置
        config = self.get_current_config()
        self.config_manager.save_last_config(config)
        event.accept()
    
    def dragEnterEvent(self, event):
        """拖入事件"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event):
        """放下事件"""
        if event.mimeData().hasUrls():
            file_paths = []
            for url in event.mimeData().urls():
                file_path = url.toLocalFile()
                # 检查是否为图片文件
                if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif')):
                    file_paths.append(file_path)
            
            if file_paths:
                self.add_images(file_paths)
                QMessageBox.information(self, "导入成功", f"成功导入 {len(file_paths)} 张图片")
            event.acceptProposedAction()
