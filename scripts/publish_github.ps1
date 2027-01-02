# 把本工程推到 GitHub（REST Git Data API，本机不需要 git）。
#
# 用法：
#   .\scripts\publish_github.ps1 -DryRun          # 只列会上传的文件，不联网
#   .\scripts\publish_github.ps1                # 建仓（若不存在）+ 推源码 + 写元信息
#   .\scripts\publish_github.ps1 -Token <PAT>    # 覆盖凭据管理器里的 token
#
# PAT 默认从 Windows 凭据管理器 target=git:https://github.com 读取
# （Generic，blob 按 UTF-16 存储；fine-grained，需 Contents/Administration/Releases 写权限）。

param(
    [string]$Token,
    [string]$Owner = "wj5666619",
    [string]$Repo = "steam-profile-toolkit",
    [string]$Source = "D:\myq\EN相目\steam美化工具",
    [string]$Description = "Steam 个人主页美化工具箱：背景切割、GIF 压缩与转换、五等分展柜、AI 抠图、批量获取背景与一键上传；PySide6 + Pillow + ffmpeg，Windows 桌面端，MIT。",
    [string]$Homepage = "https://steamcanvas.kz.ci/",
    [string[]]$Topics = @("steam", "steam-profile", "steam-background", "desktop-app", "pyside6", "pillow", "ffmpeg", "gif", "bi-refnet", "windows"),
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

# --- 凭据读取（凭据管理器 Generic，UTF-16 blob） -----------------------------------
if ([string]::IsNullOrWhiteSpace($Token)) {
    $credSrc = @'
using System;
using System.Runtime.InteropServices;
public static class GhCred {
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
    if (-not ([System.Management.Automation.PSTypeName]"GhCred").Type) {
        Add-Type -TypeDefinition $credSrc -Language CSharp
    }
    $u = ""; $b = [byte[]]@()
    [GhCred]::Read("git:https://github.com", [ref]$u, [ref]$b)
    $Token = [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10)
}
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) {
    throw "缺少 GitHub token（凭据管理器未读到，可用 -Token 传入）"
}

$Api = "https://api.github.com"
$Headers = @{
    Authorization          = "Bearer $Token"
    Accept                 = "application/vnd.github+json"
    "User-Agent"           = "steam-profile-toolkit-publisher"
    "X-GitHub-Api-Version" = "2022-11-28"
}

function Invoke-GitHub {
    param([string]$Method, [string]$Path, $Body, [int]$TimeoutSec = 300, [int]$Attempts = 8)
    $uri = $Api + $Path
    $json = $null
    if ($null -ne $Body) { $json = $Body | ConvertTo-Json -Depth 12 -Compress }
    for ($attempt = 1; ; $attempt++) {
        try {
            if ($null -eq $json) { return Invoke-RestMethod -Method $Method -Uri $uri -Headers $Headers -TimeoutSec $TimeoutSec }
            return Invoke-RestMethod -Method $Method -Uri $uri -Headers $Headers -Body $json -ContentType "application/json" -TimeoutSec $TimeoutSec
        }
        catch {
            $message = $_.Exception.Message
            $retryable = $message -match "transport connection|timed out|超时|502|503|504|temporarily|reset|closed|EOF|0 bytes|forcibly|prematurely"
            if ($attempt -ge $Attempts -or -not $retryable) { throw }
            Write-Host ("  retry " + $attempt + " after " + $message.Substring(0, [Math]::Min(70, $message.Length)))
            Start-Sleep -Seconds (2 * $attempt + 2)
        }
    }
}

# --- 收集文件：只放“别人 clone 下来能看懂、能重建”的东西 --------------------------
$skipDirNames = @(".venv", "dist", "build", "__pycache__", ".pytest_cache", ".ruff_cache", ".git", ".wrangler", "发布", "_src", "_inno", ".tmp_upstream", "SteamNeko.exe_extracted", "temp", "_img_backup", ".gradle", ".temp")
$skipExt = @(".pyc", ".log", ".onnx", ".spec.bak")
$skipRelPrefix = @("data\bin\", "data\update\", "data\resource\drivers\", "scripts\probe_", "data\resource\community-avatar", "data\template\_draft\")
$skipExact = @("data\settings.json", "data\update.json", "data\history.json", "_crash_log.txt", "_selftest.txt", "_src_main.zip", "_setup.exe", "android\local.properties")

$files = Get-ChildItem -LiteralPath $Source -Recurse -File | Where-Object {
    $rel = $_.FullName.Substring($Source.Length + 1)
    foreach ($d in $skipDirNames) { if ($rel.Split('\') -contains $d) { return $false } }
    if ($skipExt -contains $_.Extension.ToLower()) { return $false }
    foreach ($p in $skipRelPrefix) { if ($rel.StartsWith($p)) { return $false } }
    if ($skipExact -contains $rel) { return $false }
    $true
} | Sort-Object FullName

$totalMb = [math]::Round((($files | Measure-Object Length -Sum).Sum / 1MB), 1)
Write-Host ("files to upload: " + $files.Count + "  (" + $totalMb + " MB)")
if ($DryRun) { $files | ForEach-Object { "  " + $_.FullName.Substring($Source.Length + 1) }; return }

# 1. 仓库不存在就先建（空仓库，内容靠 Git Data API 推上去）
$repoExists = $true
try { [void](Invoke-GitHub -Method "Get" -Path "/repos/$Owner/$Repo") } catch { $repoExists = $false }
if (-not $repoExists) {
    [void](Invoke-GitHub -Method "Post" -Path "/user/repos" -Body @{
        name        = $Repo
        description = $Description
        homepage    = $Homepage
        private     = $false
        has_issues  = $true
        auto_init   = $false
    })
    Write-Host "repository created: $Owner/$Repo"
} else { Write-Host "repository exists: $Owner/$Repo" }

# 2. 空仓库不能直接建 blob，先塞一个 .gitignore 把 main 初始化出来
$hasMain = $true
try { [void](Invoke-GitHub -Method "Get" -Path "/repos/$Owner/$Repo/git/ref/heads/main") } catch { $hasMain = $false }
if (-not $hasMain) {
    $seedPath = Join-Path $Source ".gitignore"
    $seedBody = @{
        message = "chore: init repository"
        content = [Convert]::ToBase64String([System.IO.File]::ReadAllBytes($seedPath))
    }
    [void](Invoke-GitHub -Method "Put" -Path "/repos/$Owner/$Repo/contents/.gitignore" -Body $seedBody)
    Write-Host "repository initialized with .gitignore"
}

# 3. 逐个建 blob（大文件走 curl 兜底：Invoke-RestMethod 传大 base64 容易断）
$tree = New-Object System.Collections.ArrayList
$index = 0
foreach ($file in $files) {
    $index++
    $rel = $file.FullName.Substring($Source.Length + 1).Replace("\", "/")
    $content = [Convert]::ToBase64String([System.IO.File]::ReadAllBytes($file.FullName))
    $blob = $null
    try {
        $blob = Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/git/blobs" -Body @{ content = $content; encoding = "base64" } -Attempts 4
    }
    catch {
        Write-Host ("  curl fallback: " + $rel)
        $tmpBody = Join-Path ([IO.Path]::GetTempPath()) ("spt-blob-" + [Guid]::NewGuid().ToString("N") + ".json")
        Set-Content -LiteralPath $tmpBody -Value ((@{ content = $content; encoding = "base64" } | ConvertTo-Json -Compress)) -Encoding ascii -NoNewline
        for ($k = 1; $k -le 12; $k++) {
            $raw = & curl.exe -s -S -m 900 -X POST "$Api/repos/$Owner/$Repo/git/blobs" `
                -H "Authorization: Bearer $Token" -H "Accept: application/vnd.github+json" `
                -H "Content-Type: application/json" -H "User-Agent: steam-profile-toolkit-publisher" `
                --data-binary "@$tmpBody" 2>&1
            try { $parsed = ($raw -join "") | ConvertFrom-Json; if ($parsed.sha) { $blob = $parsed; break } } catch { }
            Write-Host ("  curl retry " + $k + " / 12")
            Start-Sleep -Seconds (3 * $k)
        }
        Remove-Item -LiteralPath $tmpBody -Force -ErrorAction SilentlyContinue
        if (-not $blob) { throw "blob 上传失败：$rel" }
    }
    [void]$tree.Add(@{ path = $rel; mode = "100644"; type = "blob"; sha = $blob.sha })
    if ($index % 20 -eq 0 -or $index -eq $files.Count) { Write-Host ("  blobs: $index / " + $files.Count) }
}

# 4. tree → commit → 更新 main
$newTree = Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/git/trees" -Body @{ tree = $tree }
Write-Host ("tree: " + $newTree.sha)

$parents = @()
try { $parents = @((Invoke-GitHub -Method "Get" -Path "/repos/$Owner/$Repo/git/ref/heads/main").object.sha) } catch { }

$skipped = $false
if ($parents.Count -gt 0) {
    $head = Invoke-GitHub -Method "Get" -Path "/repos/$Owner/$Repo/commits/main"
    if ($head.commit.tree.sha -eq $newTree.sha) {
        Write-Host ("内容无变化，跳过提交  head=" + $head.sha.Substring(0, 7))
        $commit = $head; $skipped = $true
    }
}
if (-not $skipped) {
    $commitBody = @{ message = "chore: sync source"; tree = $newTree.sha }
    if ($parents.Count -gt 0) { $commitBody.parents = $parents }
    $commit = Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/git/commits" -Body $commitBody
    Write-Host ("commit: " + $commit.sha)
    if ($parents.Count -gt 0) {
        [void](Invoke-GitHub -Method "Patch" -Path "/repos/$Owner/$Repo/git/refs/heads/main" -Body @{ sha = $commit.sha; force = $false })
    } else {
        [void](Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/git/refs" -Body @{ ref = "refs/heads/main"; sha = $commit.sha })
    }
    Write-Host "branch main updated"
}

# 5. 回读校验
$remote = Invoke-GitHub -Method "Get" -Path "/repos/$Owner/$Repo/commits/main"
if ($remote.sha -ne $commit.sha) { throw ("远端校验失败：期望 " + $commit.sha + " 实际 " + $remote.sha) }
$remoteFiles = Invoke-GitHub -Method "Get" -Path ("/repos/$Owner/$Repo/git/trees/" + $remote.commit.tree.sha + "?recursive=1")
Write-Host ("远端校验: OK  sha=" + $remote.sha.Substring(0, 7) + "  files=" + $remoteFiles.tree.Count)

# 6. 仓库元信息：描述 / 主页 / topics
[void](Invoke-GitHub -Method "Patch" -Path "/repos/$Owner/$Repo" -Body @{
    description = $Description
    homepage    = $Homepage
    has_issues  = $true
    has_wiki    = $false
})
[void](Invoke-GitHub -Method "Put" -Path "/repos/$Owner/$Repo/topics" -Body @{ names = $Topics })
Write-Host "repo metadata updated (description / homepage / topics)"

Write-Host ("done: https://github.com/$Owner/$Repo")
