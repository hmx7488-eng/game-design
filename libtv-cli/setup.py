"""LibTV CLI — AI 图片/视频生成命令行工具 (DashScope 后端)"""

from setuptools import setup, find_packages

with open("README.md", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="libtv-cli",
    version="2.1.0",
    description="AI 图片/视频生成命令行工具 (DashScope 后端)",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="LibTV Labs",
    url="https://github.com/libtv-labs/libtv-skills",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "requests>=2.25",
        "opencv-python>=4.5",
        "numpy>=1.21",
    ],
    entry_points={
        "console_scripts": [
            "libtv-image=libtv_cli.cli_image:main",
            "libtv-video=libtv_cli.cli_video:main",
            "libtv-upload=libtv_cli.cli_upload:main",
            "libtv-download=libtv_cli.cli_download:main",
            "libtv-task=libtv_cli.cli_task:main",
            "libtv-remix=libtv_cli.cli_remix:main",
            "libtv-compose=libtv_cli.cli_compose:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
