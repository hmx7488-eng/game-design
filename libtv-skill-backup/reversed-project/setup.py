"""LibTV CLI — liblib.tv AI 图片/视频生成命令行工具"""

from setuptools import setup, find_packages

with open("README.md", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="libtv-cli",
    version="1.0.2",
    description="liblib.tv AI 图片/视频生成命令行工具",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="LibTV Labs",
    url="https://github.com/libtv-labs/libtv-skills",
    packages=find_packages(),
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "libtv-create=libtv_cli.cli_create:main",
            "libtv-query=libtv_cli.cli_query:main",
            "libtv-upload=libtv_cli.cli_upload:main",
            "libtv-download=libtv_cli.cli_download:main",
            "libtv-project=libtv_cli.cli_project:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
