# 建 Release 并上传资产（REST + curl，本机无 git/gh）。
#
# 用法：
#   .\scripts\release_upload.ps1 -Version 2.1.2
#   .\scripts\release_upload.ps1 -Version 2.1.2 -DryRun
#
# PAT 默认从 Windows 凭据管理器 target=git:https://github.com 读取。

param(
    [string]$Version,
    [string]$Owner = "wj5666619",
    [string]$Repo = "steam-profile-toolkit",
    [string]$Source = "D:\myq\EN相目\steam美化工具",
    [string]$Token,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Version)) { throw "缺少 -Version" }

# --- 凭据读取（凭据管理器 Generic，UTF-16 blob） ---
if ([string]::IsNullOrWhiteSpace($Token)) {
    $credSrc = @'
using System;
using System.Runtime.InteropServices;
public static class GhCredRel {
  [StructLayout(LayoutKind.Sequential)]
  struct CREDENTIAL {
    public uint Flags; public uint Type;
    public IntPtr TargetName; public IntPtr Comment; public long LastWritten;
    public uint BlobSize; public IntPtr Blob;
    public uint Persist; public uint AttrCount; public IntPtr Attrs;
    public IntPtr Alias; public IntPtr UserName;
  }
  [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
  static extern bool CredReadW(string target, uint type, uint flags, out IntPtr cred);
  [DllImport("advapi32.dll")] static extern void CredFree(IntPtr cred);
  public static void Read(string target, out string user, out byte[] blob) {
    IntPtr p; blob = new byte[0]; user = "";
    if (!CredReadW(target, 1, 0, out p)) throw new Exception("CredRead err=" + Marshal.GetLastWin32Error());
    try {
      var c = Marshal.PtrToStructure<CREDENTIAL>(p);
      user = Marshal.PtrToStringUni(c.UserName) ?? "";
      if (c.BlobSize > 0) { blob = new byte[c.BlobSize]; Marshal.Copy(c.Blob, blob, 0, (int)c.BlobSize); }
    } finally { CredFree(p); }
  }
}
'@
    if (-not ([System.Management.Automation.PSTypeName]"GhCredRel").Type) {
        Add-Type -TypeDefinition $credSrc -Language CSharp
    }
    $u = ""; $b = [byte[]]@()
    [GhCredRel]::Read("git:https://github.com", [ref]$u, [ref]$b)
    $Token = [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10)
}
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) {
    throw "缺少 GitHub token（凭据管理器未读到，可用 -Token 传入）"
}

$Api = "https://api.github.com"
$Headers = @{
    Authorization          = "Bearer $Token"
    Accept                 = "application/vnd.github+json"
    "User-Agent"           = "steamcanvas-release"
    "X-GitHub-Api-Version" = "2022-11-28"
}

function Invoke-GitHub {
    param([string]$Method, [string]$Path, $Body, [int]$TimeoutSec = 180, [int]$Attempts = 8)
    $uri = $Api + $Path
    $json = $null
    if ($null -ne $Body) { $json = $Body | ConvertTo-Json -Depth 12 -Compress }
    for ($attempt = 1; ; $attempt++) {
        try {
            if ($null -eq $json) { return Invoke-RestMethod -Method $Method -Uri $uri -Headers $Headers -TimeoutSec $TimeoutSec }
            return Invoke-RestMethod -Method $Method -Uri $uri -Headers $Headers -Body $json -ContentType "application/json" -TimeoutSec $TimeoutSec
        } catch {
            $message = $_.Exception.Message
            $retryable = $message -match "transport connection|timed out|超时|502|503|504|temporarily|reset|prematurely|closed|EOF|0 bytes|forcibly"
            if ($attempt -ge $Attempts -or -not $retryable) { throw }
            Write-Host ("  retry " + $attempt + " after " + $message.Substring(0, [Math]::Min(70, $message.Length)))
            Start-Sleep -Seconds (2 * $attempt + 2)
        }
    }
}

$tag = "v$Version"
$notes = @"
## SteamCanvas $Version

- 作图坊新增「昵称字体」：本地生成花体、粗体、圆圈、上标、倒转等 12 种装饰字体，一键复制，不再依赖外部站点。
- 新增「文字展示柜」：多行昵称 / 简介排成展示图，可调画布尺寸、字号、对齐、行距、文字与描边颜色，支持透明底导出 PNG。
- 新增「像素点阵」：点阵绘制 / 擦除 / 反色 / 清空，前景背景色与透明底可选，按格边长导出 PNG。
- 颜色选择按钮按底色明度自适应对比文字色，浅色主题下不再白字糊底。
"@

# 资产清单：相对 dist/ 的文件；裸 exe 为自动更新下载物，zip 为手动便携包，version.json 为检查清单
$assets = @(
    "SteamCanvas-$Version.exe",
    "SteamCanvas-$Version-portable.zip",
    "publish\version.json"
)

Write-Host ("Release tag: " + $tag)
if ($DryRun) {
    foreach ($a in $assets) {
        $p = Join-Path (Join-Path $Source "dist") $a
        Write-Host ("  [dry-run] " + $a + "  exists=" + (Test-Path $p))
    }
    return
}

# 1. 建 Release（已存在则复用）
try {
    $rel = Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/releases" -Body @{
        tag_name   = $tag
        name       = "SteamCanvas $Version"
        body       = $notes
        draft      = $false
        prerelease = $false
    }
    Write-Host ("release created: " + $rel.html_url)
} catch {
    Write-Host ("create failed, reuse existing: " + $_.Exception.Message)
    $rel = Invoke-GitHub -Method "Get" -Path "/repos/$Owner/$Repo/releases/tags/$tag"
    Write-Host ("release reuse: " + $rel.html_url)
}

# 2. 清掉同名旧资产（重发时避免重复）
$existing = Invoke-GitHub -Method "Get" -Path ("/repos/$Owner/$Repo/releases/" + $rel.id + "/assets")
foreach ($asset in $assets) {
    $name = Split-Path $asset -Leaf
    $old = $existing | Where-Object { $_.name -eq $name }
    foreach ($o in $old) {
        [void](Invoke-GitHub -Method "Delete" -Path ("/repos/$Owner/$Repo/releases/assets/" + $o.id))
        Write-Host ("  removed old asset: " + $name)
    }
}

# 3. 上传资产（大文件走 curl）
$uploadBase = "https://uploads.github.com/repos/$Owner/$Repo/releases/" + $rel.id + "/assets"
foreach ($asset in $assets) {
    $p = Join-Path (Join-Path $Source "dist") $asset
    $name = Split-Path $asset -Leaf
    if (-not (Test-Path $p)) { throw "资产不存在：$p" }
    $size = (Get-Item $p).Length
    Write-Host ("  uploading " + $name + " (" + [Math]::Round($size / 1MB, 1) + " MB) ...")
    $curlOut = & curl.exe -sS --ssl-no-revoke --max-time 1800 -X POST ($uploadBase + "?name=" + [uri]::EscapeDataString($name)) `
        -H "Authorization: Bearer $Token" -H "Content-Type: application/octet-stream" `
        --data-binary ("@" + $p) | Out-String
    $resp = $curlOut | ConvertFrom-Json
    if (-not $resp.name) { throw ("上传失败：" + $name + " :: " + $curlOut) }
    Write-Host ("  uploaded: " + $resp.name + " " + $resp.size + " bytes")
}

Write-Host ("done: " + $rel.html_url)
