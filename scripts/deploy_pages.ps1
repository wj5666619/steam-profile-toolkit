# 把静态官网部署到 GitHub Pages（gh-pages 分支，REST Git Data API，本机无 git/gh）。
#
# ⚠️ 已计划下线 GitHub Pages 旧站（wj5666619.github.io/...），对外只保留主域
#    steamcanvas.kz.ci（Cloudflare Pages）。本脚本暂保留供回滚参考，**不要再执行**；
#    旧站需在仓库 Settings → Pages → Unpublish site 停用，或给 PAT 补
#    Administration:write + Pages:write 后调 DELETE /repos/.../pages。
#
# 用法：
#   .\scripts\deploy_pages.ps1 -DryRun
#   .\scripts\deploy_pages.ps1
#
# 站点文件取自本地 website/ 目录；推到 gh-pages 分支根目录（orphan 树，不含桌面源码），
# 再把 Pages 源指向 gh-pages:/。PAT 从凭据管理器 target=git:https://github.com 读取。

param(
    [string]$Token,
    [string]$Owner = "wj5666619",
    [string]$Repo = "steam-profile-toolkit",
    [string]$Source = "D:\myq\EN相目\steam美化工具\website",
    [string]$Branch = "gh-pages",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

# --- 凭据读取（凭据管理器 Generic，UTF-16 blob） ---
if ([string]::IsNullOrWhiteSpace($Token)) {
    $credSrc = @'
using System;using System.Runtime.InteropServices;
public static class GhPagesCred {
 [StructLayout(LayoutKind.Sequential)] struct C { public uint F;public uint T;public IntPtr A;public IntPtr B;public long L;public uint S;public IntPtr Bl;public uint P;public uint N;public IntPtr At;public IntPtr Al;public IntPtr U; }
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode)] static extern bool CredReadW(string t,uint ty,uint f,out IntPtr c);
 [DllImport("advapi32.dll")] static extern void CredFree(IntPtr c);
 public static void R(string t,out string u,out byte[] b){IntPtr p;b=new byte[0];u="";if(!CredReadW(t,1,0,out p))throw new Exception("e");try{var x=Marshal.PtrToStructure<C>(p);u=Marshal.PtrToStringUni(x.U);if(x.S>0){b=new byte[x.S];Marshal.Copy(x.Bl,b,0,(int)x.S);}}finally{CredFree(p);}}
}
'@
    if (-not ([System.Management.Automation.PSTypeName]"GhPagesCred").Type) { Add-Type -TypeDefinition $credSrc -Language CSharp }
    $u = ""; $b = [byte[]]@(); [GhPagesCred]::R("git:https://github.com", [ref]$u, [ref]$b)
    $Token = [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10)
}
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) { throw "缺少 GitHub token" }

$Api = "https://api.github.com"
$Headers = @{
    Authorization          = "Bearer $Token"
    Accept                 = "application/vnd.github+json"
    "User-Agent"           = "steam-profile-toolkit-pages"
    "X-GitHub-Api-Version" = "2022-11-28"
}

function Invoke-GitHub {
    param([string]$Method, [string]$Path, $Body, [int]$TimeoutSec = 300)
    $uri = $Api + $Path
    $json = $null
    if ($null -ne $Body) { $json = $Body | ConvertTo-Json -Depth 12 -Compress }
    if ($null -eq $json) { return Invoke-RestMethod -Method $Method -Uri $uri -Headers $Headers -TimeoutSec $TimeoutSec }
    return Invoke-RestMethod -Method $Method -Uri $uri -Headers $Headers -Body $json -ContentType "application/json" -TimeoutSec $TimeoutSec
}

# --- 收集站点文件 ---
$files = Get-ChildItem -LiteralPath $Source -Recurse -File | Where-Object {
    $rel = $_.FullName.Substring($Source.Length + 1)
    $_.Extension.ToLower() -notin @(".pyc", ".log") -and -not $rel.StartsWith("supabase\") -and -not $rel.StartsWith("functions\") -and -not $rel.StartsWith(".wrangler\")
} | Sort-Object FullName

Write-Host ("site files: " + $files.Count)
if ($DryRun) { $files | ForEach-Object { "  " + $_.FullName.Substring($Source.Length + 1) }; return }

# --- 逐个建 blob ---
$tree = New-Object System.Collections.ArrayList
foreach ($file in $files) {
    $rel = $file.FullName.Substring($Source.Length + 1).Replace("\", "/")
    $content = [Convert]::ToBase64String([System.IO.File]::ReadAllBytes($file.FullName))
    $blob = Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/git/blobs" -Body @{ content = $content; encoding = "base64" }
    [void]$tree.Add(@{ path = $rel; mode = "100644"; type = "blob"; sha = $blob.sha })
    Write-Host ("  blob " + $rel)
}

$newTree = Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/git/trees" -Body @{ tree = $tree }
Write-Host ("tree: " + $newTree.sha)

# orphan 提交：不带父提交，gh-pages 只放站点文件
$commit = Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/git/commits" -Body @{
    message = "docs: deploy static site to GitHub Pages"
    tree    = $newTree.sha
}
Write-Host ("commit: " + $commit.sha)

# --- 创建 / 更新 gh-pages 分支 ---
$branchExists = $true
try { [void](Invoke-GitHub -Method "Get" -Path "/repos/$Owner/$Repo/git/ref/heads/$Branch") } catch { $branchExists = $false }
if ($branchExists) {
    [void](Invoke-GitHub -Method "Patch" -Path "/repos/$Owner/$Repo/git/refs/heads/$Branch" -Body @{ sha = $commit.sha; force = $true })
} else {
    [void](Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/git/refs" -Body @{ ref = "refs/heads/$Branch"; sha = $commit.sha })
}
Write-Host ("branch " + $Branch + " updated")

# --- 启用 / 配置 Pages（legacy 分支发布） ---
$pagesBody = @{
    build_type = "legacy"
    source     = @{ branch = $Branch; path = "/" }
}
try {
    $pages = Invoke-GitHub -Method "Post" -Path "/repos/$Owner/$Repo/pages" -Body $pagesBody
    Write-Host "pages site created"
} catch {
    # 已存在则更新源
    $pages = Invoke-GitHub -Method "Put" -Path "/repos/$Owner/$Repo/pages" -Body $pagesBody
    Write-Host "pages source updated"
}

# --- 回读站点地址 ---
Start-Sleep -Seconds 3
$pages = Invoke-GitHub -Method "Get" -Path "/repos/$Owner/$Repo/pages"
Write-Host ("pages status: " + $pages.status)
Write-Host ("pages url: " + $pages.html_url)
Write-Host ("done: https://github.com/$Owner/$Repo/tree/$Branch")
