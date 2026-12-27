# Alias Pref Port

Alias Pref Port 是一个在 Windows 上运行的 Autodesk Alias 偏好设置转换工具。支持 JSON 转 2024 JSON、JSON 转 APS，以及 APS 转 2024 JSON。文件转换可离线进行，所需模板位于 assets，无需安装 Alias。

## 本地运行与打包

先安装 64 位 Python 3.14（包含 Tcl/Tk），然后在 PowerShell 中进入本目录。如果系统已有其他 Python 版本，请先选择 3.14 环境。

    python -m pip install -r requirements.txt
    python app.py
    .\build.ps1

打包完成后，程序位于 dist/AliasPrefPort.exe。构建脚本只生成本地文件。

## 修改入口

- app.py 提供窗口、拖放和转换结果界面。
- bridge.py 负责版本转换和输出命名。
- read_aps.py 负责读取和解包旧版 APS。
- updates.py 负责查询 GitHub Release、下载、校验和重启。Fork 后可修改其中的 repo，将更新检查指向自己的发布仓库。
- build_version.py 定义界面和更新比较共用的版本号。
- assets 包含界面资源及转换所需的偏好模板。发布用模板已将原作者的用户目录路径改为通用 Public 路径。

欢迎 Fork、修改或提交 Pull Request。项目原创源码及文档使用 MIT 许可证，见 LICENSE。第三方依赖各自采用上游许可证。Autodesk 名称及偏好格式归其各自权利人。
