"""主窗口UI"""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QListWidget, QGroupBox, QLabel, QSlider, QSpinBox, QComboBox,
    QLineEdit, QFileDialog, QMessageBox, QTabWidget, QColorDialog,
    QListWidgetItem, QSplitter, QRadioButton, QButtonGroup
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap, QColor
from PIL import Image
from pathlib import Path
import sys
import os

from ui.preview_widget import DraggablePreviewWidget
from core.watermark import WatermarkProcessor
from core.image_processor import ImageProcessor
from core.config import ConfigManager


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("照片水印工具")
        self.setMinimumSize(1200, 800)
        
        # 初始化管理器
        self.config_manager = ConfigManager()
        self.watermark_processor = WatermarkProcessor()
        self.image_processor = ImageProcessor()
        
        # 图片列表
        self.image_files = []
        self.current_image_index = -1
        self.current_image: Image.Image = None
        
        # 水印配置
        self.watermark_config = ConfigManager.get_default_watermark_config()
        self.watermark_image: Image.Image = None
        
        # 设置
        self.settings = self.config_manager.load_settings()
        
        # 创建UI
        self.init_ui()
        
        # 加载最后配置
        if self.settings.get('auto_load_last_config', True):
            last_config = self.config_manager.load_last_config()
            if last_config:
                self.load_config(last_config)
    
    def init_ui(self):
        """初始化UI"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        
        # 左侧：图片列表
        left_panel = self.create_left_panel()
        
        # 中间：预览窗口
        center_panel = self.create_center_panel()
        
        # 右侧：控制面板
        right_panel = self.create_right_panel()
        
        # 使用分割器
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(center_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 2)
        
        main_layout.addWidget(splitter)
    
    def create_left_panel(self) -> QWidget:
        """创建左侧面板（图片列表）"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 标题
        title = QLabel("图片列表")
        title.setStyleSheet("font-size: 14pt; font-weight: bold;")
        layout.addWidget(title)
        
        # 按钮组
        btn_layout = QHBoxLayout()
        
        self.btn_add_files = QPushButton("添加文件")
        self.btn_add_files.clicked.connect(self.add_files)
        btn_layout.addWidget(self.btn_add_files)
        
        self.btn_add_folder = QPushButton("添加文件夹")
        self.btn_add_folder.clicked.connect(self.add_folder)
        btn_layout.addWidget(self.btn_add_folder)
        
        self.btn_clear = QPushButton("清空")
        self.btn_clear.clicked.connect(self.clear_images)
        btn_layout.addWidget(self.btn_clear)
        
        layout.addLayout(btn_layout)
        
        # 图片列表
        self.image_list = QListWidget()
        self.image_list.currentRowChanged.connect(self.on_image_selected)
        layout.addWidget(self.image_list)
        
        # 导出按钮
        self.btn_export = QPushButton("导出所有图片")
        self.btn_export.setStyleSheet("font-weight: bold; padding: 10px;")
        self.btn_export.clicked.connect(self.export_images)
        layout.addWidget(self.btn_export)
        
        return panel
    
    def create_center_panel(self) -> QWidget:
        """创建中间面板（预览窗口）"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 标题
        title = QLabel("预览窗口（可拖拽水印）")
        title.setStyleSheet("font-size: 14pt; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # 预览控件
        self.preview_widget = DraggablePreviewWidget()
        self.preview_widget.watermark_moved.connect(self.on_watermark_moved)
        layout.addWidget(self.preview_widget)
        
        return panel
    
    def create_right_panel(self) -> QWidget:
        """创建右侧面板（控制面板）"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 标签页
        tab_widget = QTabWidget()
        
        # 水印设置标签页
        watermark_tab = self.create_watermark_tab()
        tab_widget.addTab(watermark_tab, "水印设置")
        
        # 导出设置标签页
        export_tab = self.create_export_tab()
        tab_widget.addTab(export_tab, "导出设置")
        
        # 模板管理标签页
        template_tab = self.create_template_tab()
        tab_widget.addTab(template_tab, "模板管理")
        
        layout.addWidget(tab_widget)
        
        return panel
    
    def create_watermark_tab(self) -> QWidget:
        """创建水印设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 水印类型选择
        type_group = QGroupBox("水印类型")
        type_layout = QVBoxLayout()
        
        self.radio_text = QRadioButton("文本水印")
        self.radio_image = QRadioButton("图片水印")
        self.radio_text.setChecked(True)
        self.radio_text.toggled.connect(self.on_watermark_type_changed)
        
        type_layout.addWidget(self.radio_text)
        type_layout.addWidget(self.radio_image)
        type_group.setLayout(type_layout)
        layout.addWidget(type_group)
        
        # 文本水印设置
        self.text_group = QGroupBox("文本水印设置")
        text_layout = QVBoxLayout()
        
        # 文本内容
        text_layout.addWidget(QLabel("文本内容:"))
        self.text_input = QLineEdit("Sample Watermark")
        self.text_input.textChanged.connect(self.update_watermark)
        text_layout.addWidget(self.text_input)
        
        # 字体大小
        font_size_layout = QHBoxLayout()
        font_size_layout.addWidget(QLabel("字体大小:"))
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(12, 200)
        self.font_size_spin.setValue(48)
        self.font_size_spin.valueChanged.connect(self.update_watermark)
        font_size_layout.addWidget(self.font_size_spin)
        text_layout.addLayout(font_size_layout)
        
        # 字体颜色
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("字体颜色:"))
        self.btn_color = QPushButton("选择颜色")
        self.btn_color.clicked.connect(self.choose_color)
        self.color_preview = QLabel()
        self.color_preview.setFixedSize(30, 30)
        self.set_color_preview(QColor(255, 255, 255))
        color_layout.addWidget(self.btn_color)
        color_layout.addWidget(self.color_preview)
        color_layout.addStretch()
        text_layout.addLayout(color_layout)
        
        self.text_group.setLayout(text_layout)
        layout.addWidget(self.text_group)
        
        # 图片水印设置
        self.image_group = QGroupBox("图片水印设置")
        image_layout = QVBoxLayout()
        
        # 选择图片
        self.btn_select_watermark = QPushButton("选择水印图片")
        self.btn_select_watermark.clicked.connect(self.select_watermark_image)
        image_layout.addWidget(self.btn_select_watermark)
        
        self.watermark_path_label = QLabel("未选择")
        self.watermark_path_label.setWordWrap(True)
        image_layout.addWidget(self.watermark_path_label)
        
        # 缩放
        scale_layout = QHBoxLayout()
        scale_layout.addWidget(QLabel("缩放:"))
        self.scale_slider = QSlider(Qt.Horizontal)
        self.scale_slider.setRange(10, 200)
        self.scale_slider.setValue(100)
        self.scale_slider.valueChanged.connect(self.update_watermark)
        self.scale_label = QLabel("100%")
        scale_layout.addWidget(self.scale_slider)
        scale_layout.addWidget(self.scale_label)
        image_layout.addLayout(scale_layout)
        
        self.image_group.setLayout(image_layout)
        self.image_group.setVisible(False)
        layout.addWidget(self.image_group)
        
        # 通用设置
        common_group = QGroupBox("通用设置")
        common_layout = QVBoxLayout()
        
        # 透明度
        opacity_layout = QHBoxLayout()
        opacity_layout.addWidget(QLabel("透明度:"))
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(70)
        self.opacity_slider.valueChanged.connect(self.update_watermark)
        self.opacity_label = QLabel("70%")
        opacity_layout.addWidget(self.opacity_slider)
        opacity_layout.addWidget(self.opacity_label)
        common_layout.addLayout(opacity_layout)
        
        # 旋转
        rotation_layout = QHBoxLayout()
        rotation_layout.addWidget(QLabel("旋转:"))
        self.rotation_slider = QSlider(Qt.Horizontal)
        self.rotation_slider.setRange(-180, 180)
        self.rotation_slider.setValue(0)
        self.rotation_slider.valueChanged.connect(self.update_watermark)
        self.rotation_label = QLabel("0°")
        rotation_layout.addWidget(self.rotation_slider)
        rotation_layout.addWidget(self.rotation_label)
        common_layout.addLayout(rotation_layout)
        
        common_group.setLayout(common_layout)
        layout.addWidget(common_group)
        
        # 位置设置
        position_group = QGroupBox("预设位置")
        position_layout = QVBoxLayout()
        
        # 九宫格按钮
        grid_layout = QHBoxLayout()
        positions = [
            ['top-left', 'top-center', 'top-right'],
            ['middle-left', 'middle-center', 'middle-right'],
            ['bottom-left', 'bottom-center', 'bottom-right']
        ]
        position_names = [
            ['左上', '上中', '右上'],
            ['左中', '正中', '右中'],
            ['左下', '下中', '右下']
        ]
        
        for i, row in enumerate(positions):
            row_layout = QHBoxLayout()
            for j, pos in enumerate(row):
                btn = QPushButton(position_names[i][j])
                btn.clicked.connect(lambda checked, p=pos: self.set_preset_position(p))
                row_layout.addWidget(btn)
            position_layout.addLayout(row_layout)
        
        position_group.setLayout(position_layout)
        layout.addWidget(position_group)
        
        layout.addStretch()
        
        return widget
    
    def create_export_tab(self) -> QWidget:
        """创建导出设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 输出格式
        format_group = QGroupBox("输出格式")
        format_layout = QVBoxLayout()
        
        format_h_layout = QHBoxLayout()
        format_h_layout.addWidget(QLabel("格式:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(['PNG', 'JPEG'])
        self.format_combo.setCurrentText(self.settings.get('output_format', 'png').upper())
        self.format_combo.currentTextChanged.connect(self.on_format_changed)
        format_h_layout.addWidget(self.format_combo)
        format_layout.addLayout(format_h_layout)
        
        # JPEG质量
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("JPEG质量:"))
        self.quality_slider = QSlider(Qt.Horizontal)
        self.quality_slider.setRange(1, 100)
        self.quality_slider.setValue(self.settings.get('jpeg_quality', 95))
        self.quality_label = QLabel(f"{self.quality_slider.value()}")
        self.quality_slider.valueChanged.connect(
            lambda v: self.quality_label.setText(str(v))
        )
        quality_layout.addWidget(self.quality_slider)
        quality_layout.addWidget(self.quality_label)
        format_layout.addLayout(quality_layout)
        
        format_group.setLayout(format_layout)
        layout.addWidget(format_group)
        
        # 文件命名
        naming_group = QGroupBox("文件命名")
        naming_layout = QVBoxLayout()
        
        naming_layout.addWidget(QLabel("前缀:"))
        self.prefix_input = QLineEdit(self.settings.get('filename_prefix', ''))
        naming_layout.addWidget(self.prefix_input)
        
        naming_layout.addWidget(QLabel("后缀:"))
        self.suffix_input = QLineEdit(self.settings.get('filename_suffix', '_watermarked'))
        naming_layout.addWidget(self.suffix_input)
        
        naming_group.setLayout(naming_layout)
        layout.addWidget(naming_group)
        
        layout.addStretch()
        
        return widget
    
    def create_template_tab(self) -> QWidget:
        """创建模板管理标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 保存模板
        save_group = QGroupBox("保存当前设置为模板")
        save_layout = QHBoxLayout()
        
        self.template_name_input = QLineEdit()
        self.template_name_input.setPlaceholderText("输入模板名称")
        save_layout.addWidget(self.template_name_input)
        
        btn_save_template = QPushButton("保存")
        btn_save_template.clicked.connect(self.save_template)
        save_layout.addWidget(btn_save_template)
        
        save_group.setLayout(save_layout)
        layout.addWidget(save_group)
        
        # 模板列表
        list_group = QGroupBox("已保存的模板")
        list_layout = QVBoxLayout()
        
        self.template_list = QListWidget()
        self.refresh_template_list()
        list_layout.addWidget(self.template_list)
        
        # 模板操作按钮
        btn_layout = QHBoxLayout()
        
        btn_load_template = QPushButton("加载")
        btn_load_template.clicked.connect(self.load_template)
        btn_layout.addWidget(btn_load_template)
        
        btn_delete_template = QPushButton("删除")
        btn_delete_template.clicked.connect(self.delete_template)
        btn_layout.addWidget(btn_delete_template)
        
        list_layout.addLayout(btn_layout)
        list_group.setLayout(list_layout)
        layout.addWidget(list_group)
        
        layout.addStretch()
        
        return widget
    
    def add_files(self):
        """添加文件"""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "选择图片文件",
            "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff *.tif)"
        )
        
        if files:
            for file in files:
                if file not in self.image_files:
                    self.image_files.append(file)
                    self.image_list.addItem(Path(file).name)
            
            if self.current_image_index == -1:
                self.image_list.setCurrentRow(0)
    
    def add_folder(self):
        """添加文件夹"""
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹")
        
        if folder:
            files = self.image_processor.get_files_from_folder(folder)
            for file in files:
                if file not in self.image_files:
                    self.image_files.append(file)
                    self.image_list.addItem(Path(file).name)
            
            if self.current_image_index == -1 and files:
                self.image_list.setCurrentRow(0)
    
    def clear_images(self):
        """清空图片列表"""
        self.image_files.clear()
        self.image_list.clear()
        self.current_image_index = -1
        self.current_image = None
        self.preview_widget.set_base_image(None)
    
    def on_image_selected(self, index):
        """图片选择事件"""
        if 0 <= index < len(self.image_files):
            self.current_image_index = index
            self.load_current_image()
    
    def load_current_image(self):
        """加载当前图片"""
        if self.current_image_index >= 0:
            file_path = self.image_files[self.current_image_index]
            self.current_image = self.image_processor.load_image(file_path)
            if self.current_image:
                self.preview_widget.set_base_image(self.current_image)
                self.update_watermark()
    
    def on_watermark_type_changed(self):
        """水印类型改变事件"""
        is_text = self.radio_text.isChecked()
        self.text_group.setVisible(is_text)
        self.image_group.setVisible(not is_text)
        self.watermark_config['type'] = 'text' if is_text else 'image'
        self.update_watermark()
    
    def choose_color(self):
        """选择颜色"""
        color = QColorDialog.getColor()
        if color.isValid():
            self.set_color_preview(color)
            self.watermark_config['color'] = (color.red(), color.green(), color.blue())
            self.update_watermark()
    
    def set_color_preview(self, color: QColor):
        """设置颜色预览"""
        self.color_preview.setStyleSheet(
            f"background-color: rgb({color.red()}, {color.green()}, {color.blue()}); border: 1px solid #ccc;"
        )
    
    def select_watermark_image(self):
        """选择水印图片"""
        file, _ = QFileDialog.getOpenFileName(
            self,
            "选择水印图片",
            "",
            "图片文件 (*.png *.jpg *.jpeg)"
        )
        
        if file:
            self.watermark_config['image_path'] = file
            self.watermark_path_label.setText(Path(file).name)
            self.update_watermark()
    
    def set_preset_position(self, preset: str):
        """设置预设位置"""
        if not self.current_image or not self.watermark_image:
            return
        
        position = self.watermark_processor.get_preset_position(
            (self.current_image.width, self.current_image.height),
            (self.watermark_image.width, self.watermark_image.height),
            preset
        )
        
        self.watermark_config['position'] = position
        self.watermark_config['preset_position'] = preset
        self.preview_widget.set_watermark_position(*position)
    
    def on_watermark_moved(self, x: int, y: int):
        """水印移动事件"""
        self.watermark_config['position'] = (x, y)
    
    def update_watermark(self):
        """更新水印"""
        if not self.current_image:
            return
        
        # 更新配置
        self.watermark_config['opacity'] = self.opacity_slider.value() / 100.0
        self.watermark_config['rotation'] = self.rotation_slider.value()
        self.opacity_label.setText(f"{self.opacity_slider.value()}%")
        self.rotation_label.setText(f"{self.rotation_slider.value()}°")
        
        # 生成水印图片
        if self.watermark_config['type'] == 'text':
            # 文本水印
            text = self.text_input.text()
            if not text:
                self.watermark_image = None
                self.preview_widget.set_watermark_image(None)
                return
            
            self.watermark_config['text'] = text
            self.watermark_config['font_size'] = self.font_size_spin.value()
            
            self.watermark_image = self.watermark_processor.text_to_image(
                text,
                self.watermark_config['font_size'],
                self.watermark_config['color']
            )
        else:
            # 图片水印
            if not self.watermark_config.get('image_path'):
                self.watermark_image = None
                self.preview_widget.set_watermark_image(None)
                return
            
            wm_img = self.image_processor.load_image(self.watermark_config['image_path'])
            if not wm_img:
                return
            
            # 缩放
            scale = self.scale_slider.value() / 100.0
            self.watermark_config['scale'] = scale
            self.scale_label.setText(f"{self.scale_slider.value()}%")
            
            if scale != 1.0:
                new_size = (
                    int(wm_img.width * scale),
                    int(wm_img.height * scale)
                )
                wm_img = wm_img.resize(new_size, Image.Resampling.LANCZOS)
            
            self.watermark_image = wm_img.convert('RGBA')
        
        # 应用旋转和透明度
        if self.watermark_image:
            wm = self.watermark_image.copy()
            
            # 旋转
            if self.watermark_config['rotation'] != 0:
                wm = wm.rotate(
                    self.watermark_config['rotation'],
                    expand=True,
                    resample=Image.Resampling.BICUBIC
                )
            
            # 透明度
            if self.watermark_config['opacity'] < 1.0:
                alpha = wm.split()[3]
                alpha = alpha.point(lambda p: int(p * self.watermark_config['opacity']))
                wm.putalpha(alpha)
            
            self.preview_widget.set_watermark_image(wm)
    
    def on_format_changed(self, format_text):
        """格式改变事件"""
        self.settings['output_format'] = format_text.lower()
    
    def export_images(self):
        """导出所有图片"""
        if not self.image_files:
            QMessageBox.warning(self, "警告", "请先添加图片!")
            return
        
        if not self.watermark_image:
            QMessageBox.warning(self, "警告", "请先设置水印!")
            return
        
        # 选择输出文件夹
        output_folder = QFileDialog.getExistingDirectory(self, "选择输出文件夹")
        if not output_folder:
            return
        
        # 检查是否与原文件夹相同
        for img_file in self.image_files:
            if self.image_processor.is_same_folder(img_file, output_folder):
                QMessageBox.warning(self, "警告", "不能导出到原文件夹!")
                return
        
        # 导出设置
        output_format = self.format_combo.currentText().lower()
        quality = self.quality_slider.value()
        prefix = self.prefix_input.text()
        suffix = self.suffix_input.text()
        
        # 处理每张图片
        success_count = 0
        for img_file in self.image_files:
            try:
                # 加载图片
                img = self.image_processor.load_image(img_file)
                if not img:
                    continue
                
                # 应用水印
                result = self.watermark_processor.apply_image_watermark(
                    img,
                    self.watermark_image,
                    self.watermark_config['position'],
                    1.0,  # 透明度已在水印图片中应用
                    1.0,
                    0.0   # 旋转已在水印图片中应用
                )
                
                # 生成输出文件名
                output_path = self.image_processor.generate_output_filename(
                    img_file,
                    output_folder,
                    prefix,
                    suffix,
                    output_format
                )
                
                # 保存
                if self.image_processor.save_image(
                    result,
                    output_path,
                    quality,
                    True,
                    img_file
                ):
                    success_count += 1
            
            except Exception as e:
                print(f"处理图片失败: {img_file}, 错误: {e}")
        
        QMessageBox.information(
            self,
            "完成",
            f"成功导出 {success_count}/{len(self.image_files)} 张图片!"
        )
        
        # 保存最后配置
        self.save_current_config()
    
    def save_template(self):
        """保存模板"""
        name = self.template_name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "警告", "请输入模板名称!")
            return
        
        config = self.get_current_config()
        if self.config_manager.save_template(name, config):
            QMessageBox.information(self, "成功", "模板保存成功!")
            self.template_name_input.clear()
            self.refresh_template_list()
        else:
            QMessageBox.warning(self, "错误", "模板保存失败!")
    
    def load_template(self):
        """加载模板"""
        current_item = self.template_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请选择一个模板!")
            return
        
        name = current_item.text()
        config = self.config_manager.load_template(name)
        if config:
            self.load_config(config)
            QMessageBox.information(self, "成功", "模板加载成功!")
        else:
            QMessageBox.warning(self, "错误", "模板加载失败!")
    
    def delete_template(self):
        """删除模板"""
        current_item = self.template_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "警告", "请选择一个模板!")
            return
        
        name = current_item.text()
        reply = QMessageBox.question(
            self,
            "确认",
            f"确定要删除模板 '{name}' 吗?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.config_manager.delete_template(name):
                QMessageBox.information(self, "成功", "模板删除成功!")
                self.refresh_template_list()
            else:
                QMessageBox.warning(self, "错误", "模板删除失败!")
    
    def refresh_template_list(self):
        """刷新模板列表"""
        self.template_list.clear()
        templates = self.config_manager.list_templates()
        self.template_list.addItems(templates)
    
    def get_current_config(self) -> dict:
        """获取当前配置"""
        return self.watermark_config.copy()
    
    def load_config(self, config: dict):
        """加载配置"""
        self.watermark_config = config.copy()
        
        # 设置UI
        if config['type'] == 'text':
            self.radio_text.setChecked(True)
            self.text_input.setText(config.get('text', ''))
            self.font_size_spin.setValue(config.get('font_size', 48))
            color = config.get('color', (255, 255, 255))
            self.set_color_preview(QColor(color[0], color[1], color[2]))
        else:
            self.radio_image.setChecked(True)
            img_path = config.get('image_path', '')
            if img_path:
                self.watermark_path_label.setText(Path(img_path).name)
                self.scale_slider.setValue(int(config.get('scale', 1.0) * 100))
        
        self.opacity_slider.setValue(int(config.get('opacity', 0.7) * 100))
        self.rotation_slider.setValue(int(config.get('rotation', 0)))
        
        self.update_watermark()
    
    def save_current_config(self):
        """保存当前配置为最后配置"""
        config = self.get_current_config()
        self.config_manager.save_last_config(config)
    
    def closeEvent(self, event):
        """关闭事件"""
        self.save_current_config()
        
        # 保存设置
        self.settings['output_format'] = self.format_combo.currentText().lower()
        self.settings['jpeg_quality'] = self.quality_slider.value()
        self.settings['filename_prefix'] = self.prefix_input.text()
        self.settings['filename_suffix'] = self.suffix_input.text()
        self.config_manager.save_settings(self.settings)
        
        event.accept()
