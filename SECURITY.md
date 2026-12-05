# Security, Privacy & Code Signing Policies

## Security Policy

### Supported Versions

| Version | Supported |
| :--- | :--- |
| `1.x` | Yes |

### Reporting a Vulnerability

If you discover a security vulnerability in **Moyu Salary Card (摸鱼薪资卡)**, please report it responsibly via:

- GitHub Security Advisories: https://github.com/1987566643/moyu-salary-card/security/advisories
- Or by opening an issue at: https://github.com/1987566643/moyu-salary-card/issues

如发现安全漏洞，请通过 GitHub Security Advisories 或仓库 Issues 进行反馈。

---

## Privacy Policy

**Moyu Salary Card (摸鱼薪资卡)** is a 100% local, offline Windows desktop application:

- **Zero Network Activity:** The application makes no outbound network requests and contains no analytics, telemetry, crash-upload services, or remote tracking.
- **No Personal Data Collection:** Salary figures, work schedules, and UI preferences entered by the user never leave the local machine.
- **Local-Only Storage:** Configuration is stored strictly locally on the user's machine at `%APPDATA%\MoyuSalaryCard\config.json`, and local crash diagnostics (if any) remain on disk without transmission.

**隐私声明**：《摸鱼薪资卡》是一款纯本地离线运行的 Windows 桌面应用，不发起任何网络请求，不收集任何遥测或个人薪资数据，所有配置均仅保存在本机 `%APPDATA%\MoyuSalaryCard\config.json`。

---

## Code Signing Policy

Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

> *Note: This attribution applies to official signed releases built and signed through the SignPath pipeline once enabled. Earlier or unsigned releases remain verifiable via `SHA256SUMS.txt` and GitHub Artifact Attestations.*

### Team Roles & Responsibilities

- **Maintainer / Committer / Reviewer:** `@1987566643`
- **Release Approver:** `@1987566643`

### Build & Signing Scope

- **Reproducible CI Build:** Official release binaries are built exclusively from the public source code in this repository on GitHub-hosted `windows-latest` runners via [`.github/workflows/release.yml`](.github/workflows/release.yml).
- **In-Scope Binaries:**
  - `MoyuSalaryCard-Portable.exe` (single-file portable executable)
  - `MoyuSalaryCard.exe` inside `MoyuSalaryCard-Windows-x64.zip` (green folder distribution)
- **Third-Party Dependencies:** Upstream runtime components (CPython, PySide6 / Qt, and standard Windows runtime DLLs) are bundled unmodified with their upstream signatures (or unsigned as shipped upstream).

### Integrity & Provenance Verification

All official release assets include `SHA256SUMS.txt` and GitHub Build Provenance Attestations, which can be verified locally with:

```powershell
Get-FileHash MoyuSalaryCard-Windows-x64.zip -Algorithm SHA256
gh attestation verify MoyuSalaryCard-Windows-x64.zip -R 1987566643/moyu-salary-card
```

所有正式发布版本均在 GitHub 官方托管 Runner 上从公开源码自动构建，并附带 `SHA256SUMS.txt` 与 GitHub 构建溯源证明，接入 SignPath Foundation 审批后将自动完成可信代码签名。
