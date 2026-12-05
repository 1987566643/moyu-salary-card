<div align="center">
  <img src="assets/icon.svg" alt="摸鱼薪资卡 Logo" width="88" height="88" />
  <h1>摸鱼薪资卡 (Moyu Salary Card)</h1>
  <p>轻量化 Windows 桌面悬浮实时进账工资卡 —— 让每一秒摸鱼都看得见进账</p>

  <p>
    <a href="https://github.com/1987566643/moyu-salary-card/actions/workflows/ci.yml">
      <img src="https://github.com/1987566643/moyu-salary-card/actions/workflows/ci.yml/badge.svg" alt="Windows CI" />
    </a>
    <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?logo=windows" alt="Windows 10/11" />
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/UI-PySide6-41CD52?logo=qt&logoColor=white" alt="PySide6" />
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/License-MIT-E8C067" alt="MIT License" />
    </a>
  </p>
</div>

<p align="center">
  <img src="assets/screenshots/overview_banner.png" alt="摸鱼薪资卡 5 大模式总览" width="100%" />
</p>

---

## 核心亮点

- **实时秒薪计算**：支持月薪 + 固定上下班时间，可选扣除午休时间，支持 `21.75` 固定计薪天数或**当月实际工作日**计算，支持双休 / 单休 / 每天模式，并具备亚秒级精度。
- **5 套风格主题一键切换**：涵盖趣味落币、招财桌宠、红盘股市伪装、电子木鱼与极简隐身，满足不同办公场景。
- **可调跳钱频率（0.1 秒 – 1.0 秒）**：全主题（含电子木鱼）均支持 `0.1s–1.0s` 高速高频跳钱，默认展示 **4 位小数**，搭配机械里程表式**数字滚动**与默认静音的**耳机轻音效**。
- **全局老板键（默认 `Alt+Q`）**：通过 Win32 `RegisterHotKey` 实现跨软件瞬间隐藏/恢复，隐藏时**绝不弹系统通知**。
- **桌面应用级体验**：无边框圆角悬浮窗、自由拖拽与屏幕边缘吸附、多屏位置记忆、`Ctrl + 滚轮` 调透明度、始终置顶、**开机自动运行**、单实例防重开以及「关于」面板。
- **本地隐私零联网**：所有薪资与偏好仅保存在本机 `%APPDATA%\MoyuSalaryCard\config.json`，不上传任何数据。

---

## 5 套内置主题

| 主题 | 风格定位 | 特色动效 / 交互 |
| :--- | :--- | :--- |
| **轻松趣味** | 暖奶油质感卡片 | 60fps 旋转金币落入红绳钱袋，果冻弹跳 + 轻点钱袋额外撒币 |
| **招财萌宠** | 办公陪伴桌宠 | 矢量招财猫随工作/午休/下班/休假切换表情，轻点撸猫送爱心撒币 |
| **红盘行情** | A 股行情伪装终端 | 深红终端 + 实时上升红线 K 线图 + 金库粒子流（`MKT · LIVE`） |
| **电子木鱼** | 赛博修仙解压 | 朱红描金独奏木鱼，锤头直敲正上方，敲一下跳一次钱；`0.1s–1.0s` 频率可调，点击敲出「功德 +1」「老板不来 +1」等祝福 |
| **低调隐身** | 极简系统状态条 | 超窄低对比度等宽数字，无动画，适合高危办公环境常驻 |

---

## 效果预览

<table>
  <tr>
    <td width="50%" align="center">
      <strong>01 · 轻松趣味</strong><br />
      <img src="assets/screenshots/theme_playful.png" alt="轻松趣味模式效果图" width="100%" /><br />
      <sub>暖奶油质感卡片 + 60fps 金币旋转落袋弹跳，轻点钱袋额外撒币</sub>
    </td>
    <td width="50%" align="center">
      <strong>02 · 招财萌宠</strong><br />
      <img src="assets/screenshots/theme_pet.png" alt="招财萌宠模式效果图" width="100%" /><br />
      <sub>招财猫随工时切换表情，轻点猫猫挥爪撒币并飘出爱心</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>03 · 红盘行情</strong><br />
      <img src="assets/screenshots/theme_cyber.png" alt="红盘行情模式效果图" width="100%" /><br />
      <sub>A 股红盘终端伪装 + 实时上升红色 K 线图与金库粒子流</sub>
    </td>
    <td width="50%" align="center">
      <strong>04 · 电子木鱼</strong><br />
      <img src="assets/screenshots/theme_muyu.png" alt="电子木鱼模式效果图" width="100%" /><br />
      <sub>朱红描金独奏木鱼，锤头直敲正上方，敲一下跳一次钱且频率可调（0.1s–1.0s）</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <strong>05 · 低调隐身</strong><br />
      <img src="assets/screenshots/theme_stealth.png" alt="低调隐身模式效果图" width="100%" /><br />
      <sub>极简窄条防偷窥，配合 Alt+Q 全局老板键瞬间隐身且绝不弹通知</sub>
    </td>
    <td width="50%" align="center">
      <strong>参数与交互设置面板</strong><br />
      <img src="assets/screenshots/settings_dialog.png" alt="设置面板效果图" width="100%" /><br />
      <sub>支持月薪/工作日、午休扣除、跳钱间隔（0.1s–1.0s）与实时预览</sub>
    </td>
  </tr>
</table>

---

## 常用交互与快捷键

| 操作 | 效果 |
| :--- | :--- |
| **左键拖拽卡片** | 自由移动，靠近屏幕边缘 12px 自动吸附并记忆位置 |
| **轻点右侧动效区** | 触发撒币 / 撸猫爱心 / 敲木鱼随机功德文案 |
| **`Ctrl + 鼠标滚轮`** | 快捷调节卡片透明度（`25% – 100%`） |
| **悬停右上角工具栏** | 切换主题 / 置顶开关 / 设置 / 隐藏 / 关闭退出 |
| **右键卡片 / 系统托盘** | 切换主题、跳钱频率、演示预览模式、开机自启、设置与关于 |
| **`Alt + Q`（可自定义）** | 全局老板键，一键隐身与唤醒 |

> **提示**：如果你在下班后或周末打开软件，可在右键或托盘菜单勾选「**演示预览模式**」（或启动时加 `--demo`）体验实时进账与动效。

---

## 安装与运行

### 方式一：直接下载绿色版（无需 Python）
前往 GitHub [Releases](https://github.com/1987566643/moyu-salary-card/releases) 下载：
- `MoyuSalaryCard-Windows-x64.zip`（**推荐，绿色解压版**）：解压后直接运行 `MoyuSalaryCard.exe`，启动更快，且比单文件自解压版更不易触发杀毒软件误报。
- `MoyuSalaryCard-Portable.exe`：单文件便携版，双击即用。
- `SHA256SUMS.txt`：发布包哈希校验文件，可用于核对文件完整性。

### 首次运行提示、完整性校验与代码签名
由于开源个人软件在完成可信代码签名之前缺少商业发布者证书，从互联网下载的 `.exe` 首次运行时可能会触发 Windows Defender SmartScreen 提示（「Windows 已保护你的电脑 / 未知发布者」）。你可以通过以下任一方式确认放行或核验构建来源：
1. **放行首次运行**：在 SmartScreen 弹窗中点击「**更多信息**」→「**仍要运行**」；或在运行前右键文件 → **属性** → 勾选底部的「**解除锁定**」后点击确定。
2. **校验文件哈希与构建溯源**：所有正式发布均在 GitHub 官方托管 Runner 上由公开源码自动构建，并附带 `SHA256SUMS.txt` 与 GitHub Build Provenance 构建溯源证明：
   ```powershell
   # 核对本地文件 SHA256（与 Release 附件 SHA256SUMS.txt 比对）
   Get-FileHash MoyuSalaryCard-Windows-x64.zip -Algorithm SHA256

   # 使用 GitHub CLI 校验构件确由本仓库官方 Release 工作流产出
   gh attestation verify MoyuSalaryCard-Windows-x64.zip -R 1987566643/moyu-salary-card
   ```
3. **代码签名与隐私策略**：本项目已配置 [SignPath Foundation](https://signpath.org/) 免费开源代码签名集成流程（审批通过并配置密钥后将自动签名发布），详见 [SECURITY.md（安全、隐私与代码签名策略）](SECURITY.md)（包含 [Code Signing Policy](SECURITY.md#code-signing-policy) 与 [Privacy Policy](SECURITY.md#privacy-policy)）。

### 方式二：从源码运行
```powershell
git clone https://github.com/1987566643/moyu-salary-card.git
cd moyu-salary-card
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
之后直接双击 `run.bat`（无黑框后台启动），或在终端运行：
```powershell
.\.venv\Scripts\python.exe main.py
```

---

## 自行打包与制作安装包

项目内置多分辨率 `.ico` 矢量生成器、裁剪优化的 PyInstaller spec 与 Inno Setup 安装脚本：

```powershell
# 1. 打单文件便携 EXE -> dist\MoyuSalaryCard.exe
.\build_exe.ps1 -Mode onefile

# 2. 打绿色免解压目录 -> dist\MoyuSalaryCard\
.\build_exe.ps1 -Mode onedir

# 3. 编译 Windows 安装向导（需本机已安装 Inno Setup 6） -> release\MoyuSalaryCard-Setup-1.0.0.exe
.\build_exe.ps1 -Mode installer
```

---

## 项目结构

```text
moyu-salary-card/
├── main.py                    # 应用入口、Windows AUMID、单实例守卫与崩溃日志
├── run.bat                    # Windows 无控制台启动脚本
├── build_exe.ps1              # 一键测试、生成图标与打包脚本
├── README.md                  # 项目说明与使用文档
├── SECURITY.md                # 安全策略、隐私声明与 SignPath 代码签名策略
├── pyproject.toml             # PEP 621 项目元数据
├── requirements.txt           # 运行依赖 (PySide6-Essentials)
├── assets/
│   ├── icon.svg               # 开源仓库矢量 Logo
│   └── screenshots/           # README 各模式与设置面板效果预览图
├── core/
│   ├── meta.py                # 应用名称、版本号与仓库元数据
│   ├── config.py              # JSON 配置持久化与参数校验
│   ├── calculator.py          # 薪资计算引擎（含亚秒级进度与演示模式）
│   ├── hotkey.py              # Win32 全局老板键注册与原生事件过滤
│   ├── sound.py               # 纯内存合成清脆落币 / 木鱼轻音效
│   └── autostart.py           # HKCU 注册表开机自动运行管理
├── ui/
│   ├── themes.py              # 5 套主题配色与 QSS 样式
│   ├── icons.py               # 纯 QPainter 矢量徽章与工具栏图标
│   ├── coin_bag.py            # 钱袋物理组件
│   ├── rolling_amount.py      # 机械里程表式数字滚动组件
│   ├── stages.py              # 4 套动态舞台（钱袋/招财猫/红盘K线/独奏木鱼）
│   ├── salary_card.py         # 无边框悬浮主卡
│   ├── settings_dialog.py     # 薪资、工时、频率与快捷键设置弹窗
│   ├── about_dialog.py        # 关于弹窗与配置目录快捷入口
│   └── tray.py                # 系统托盘图标与菜单控制器
├── packaging/
│   ├── MoyuSalaryCard.spec    # PyInstaller 裁剪打包配置
│   ├── MoyuSalaryCard.iss     # Inno Setup 6 Windows 安装包脚本
│   └── version_info.txt       # Windows EXE 版本属性信息
├── scripts/
│   ├── generate_icon.py       # 多分辨率 Windows .ico 生成器
│   ├── generate_showcase.py   # 高分模式效果图与总览海报生成脚本
│   └── generate_promo_video.py # 1080p 宣传视频与同步音效生成脚本
└── tests/                     # 单元测试套件
```

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
