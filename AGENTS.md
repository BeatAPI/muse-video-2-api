# muse-video-2-api - BeatAPI 调用示例与 Python 发行包

Python 3.10+ + setuptools + unittest

src/beatapi_muse_video_2/ 提供 beatapi-muse-video-2 的 SDK 与 CLI。
python/ 保留独立运行的仓库示例。
tests/ 使用模拟响应验证客户端。
pyproject.toml 定义发行元数据和命令入口。
PYPI_README.md 只用于 PyPI 长描述。
使用 uv build 构建，不提交 dist/。
