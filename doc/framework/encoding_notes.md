# PowerShell 中文显示说明

项目文件统一使用 UTF-8 编码。若在 PowerShell 中使用 `Get-Content` 或运行脚本时看到中文乱码，通常是当前终端会话的输入/输出编码没有切到 UTF-8，并不代表文件已经损坏。

推荐在进入项目后先执行：

```powershell
.\scripts\use_utf8_console.ps1
```

该脚本只影响当前 PowerShell 会话：

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
chcp 65001
```

检查仓库文本编码：

```powershell
F:\conda\envs\cubesat_env\python.exe scripts\check_text_encoding.py
```

约定：

- 源码中的终端提示尽量使用英文，降低 PowerShell 乱码概率。
- README、设计文档、配置说明和生成报告可以保留中文。
- 新增文本文件使用 UTF-8 保存。
