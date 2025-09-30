"""打包脚本 - 使用PyInstaller打包为exe"""
import os
import sys
import shutil
from pathlib import Path


def build():
    """执行打包"""
    print("开始打包程序...")
    
    # 清理之前的打包文件
    if Path('dist').exists():
        shutil.rmtree('dist')
    if Path('build').exists():
        shutil.rmtree('build')
    
    # PyInstaller命令
    cmd = [
        'pyinstaller',
        '--name=照片水印工具',
        '--windowed',  # 不显示控制台窗口
        '--onefile',   # 打包为单个exe
        '--clean',     # 清理临时文件
        '--noconfirm', # 不确认覆盖
        'main.py'
    ]
    
    # 执行打包
    os.system(' '.join(cmd))
    
    print("\n打包完成！")
    print(f"可执行文件位置: {Path('dist').absolute()}")


if __name__ == '__main__':
    build()
