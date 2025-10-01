"""
打包脚本
使用PyInstaller将应用打包为Windows可执行文件
"""

import os
import subprocess
import sys
import shutil


def build_exe():
    """构建可执行文件"""
    print("开始打包应用...")
    
    # PyInstaller参数
    params = [
        'pyinstaller',
        '--name=PhotoWatermark',  # 应用名称
        '--windowed',  # 无控制台窗口
        '--onefile',  # 打包成单个文件
        '--clean',  # 清理临时文件
        '--noconfirm',  # 不询问确认
        '--paths=src',  # 添加模块搜索路径
        '--hidden-import=gui',  # 明确导入 gui 模块
        '--hidden-import=watermark',  # 明确导入 watermark 模块
        '--hidden-import=config_manager',  # 明确导入 config_manager 模块
        'src/main.py',  # 入口文件
    ]
    
    # 添加图标（如果存在）
    if os.path.exists('icon.ico'):
        params.insert(-1, '--icon=icon.ico')
    
    try:
        # 执行打包
        result = subprocess.run(params, check=True)
        
        if result.returncode == 0:
            print("\n[成功] 打包成功!")
            print(f"可执行文件位于: dist/PhotoWatermark.exe")
        else:
            print("\n[失败] 打包失败")
            sys.exit(1)
            
    except subprocess.CalledProcessError as e:
        print(f"\n[失败] 打包失败: {e}")
        sys.exit(1)
    except FileNotFoundError:
        print("\n[错误] 未找到 pyinstaller")
        print("请先安装: pip install pyinstaller")
        sys.exit(1)


def clean():
    """清理构建文件"""
    print("清理构建文件...")
    
    dirs_to_remove = ['build', 'dist', '__pycache__']
    files_to_remove = ['PhotoWatermark.spec']
    
    for d in dirs_to_remove:
        if os.path.exists(d):
            shutil.rmtree(d)
            print(f"已删除: {d}/")
    
    for f in files_to_remove:
        if os.path.exists(f):
            os.remove(f)
            print(f"已删除: {f}")
    
    print("清理完成")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == 'clean':
        clean()
    else:
        build_exe()
