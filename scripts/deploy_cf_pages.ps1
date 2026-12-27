# 把静态官网部署到 Cloudflare Pages（wrangler 直传，本机无 Git/无全局 wrangler）。
#
# 用法：
#   .\scripts\deploy_cf_pages.ps1 -DryRun
#   .\scripts\deploy_cf_pages.ps1
#   .\scripts\deploy_cf_pages.ps1 -Token <CF_API_TOKEN>
#
# 站点文件取自本地 website/（排除 supabase/ 后端 SQL），组装到 dist/pages/ 后由
# wrangler 直传到 Pages 项目，并可选绑定自定义域名。
# Token 读取顺序：环境变量 CLOUDFLARE_API_TOKEN → 凭据管理器 target=cloudflare:api-token。

param(
    [string]$Token,
    [string]$ProjectName = "steamcanvas",
    [string]$Domain = "steamcanvas.kz.ci",
    [string]$Source = "D:\myq\EN相目\steam美化工具\website",
    [string]$OutDir = "D:\myq\EN相目\steam美化工具\dist\pages",
    [string]$Branch = "main",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

# --- 凭据读取（环境变量优先，其次凭据管理器 Generic，UTF-16 blob）；DryRun 不强制 ---
if ([string]::IsNullOrWhiteSpace($Token)) { $Token = $env:CLOUDFLARE_API_TOKEN }
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) {
    $credSrc = @'
using System;using System.Runtime.InteropServices;
public static class CfCred {
 [StructLayout(LayoutKind.Sequential)] struct C { public uint F;public uint T;public IntPtr A;public IntPtr B;public long L;public uint S;public IntPtr Bl;public uint P;public uint N;public IntPtr At;public IntPtr Al;public IntPtr U; }
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode)] static extern bool CredReadW(string t,uint ty,uint f,out IntPtr c);
 [DllImport("advapi32.dll")] static extern void CredFree(IntPtr c);
 public static void R(string t,out string u,out byte[] b){IntPtr p;b=new byte[0];u="";if(!CredReadW(t,1,0,out p))throw new Exception("e");try{var x=Marshal.PtrToStructure<C>(p);u=Marshal.PtrToStringUni(x.U);if(x.S>0){b=new byte[x.S];Marshal.Copy(x.Bl,b,0,(int)x.S);}}finally{CredFree(p);}}
}
'@
    if (-not ([System.Management.Automation.PSTypeName]"CfCred").Type) { Add-Type -TypeDefinition $credSrc -Language CSharp }
    $u = ""; $b = [byte[]]@(); [CfCred]::R("cloudflare:api-token", [ref]$u, [ref]$b)
    $Token = [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10)
}
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) { throw "缺少 Cloudflare API Token（环境变量 CLOUDFLARE_API_TOKEN 或凭据管理器 cloudflare:api-token）" }

$CfApi = "https://api.cloudflare.com/client/v4"
$Headers = @{ Authorization = "Bearer $Token"; "Content-Type" = "application/json" }

# --- 收集站点文件（排除后端 SQL 与缓存） ---
$allFiles = Get-ChildItem -LiteralPath $Source -Recurse -File | Where-Object {
    $rel = $_.FullName.Substring($Source.Length + 1)
    $_.Extension.ToLower() -notin @(".pyc", ".log") -and -not $rel.StartsWith("supabase\") -and -not $rel.StartsWith(".wrangler\")
} | Sort-Object FullName

$staticFiles = $allFiles | Where-Object { -not $_.FullName.Substring($Source.Length + 1).StartsWith("functions\") }
$funcFiles   = $allFiles | Where-Object { $_.FullName.Substring($Source.Length + 1).StartsWith("functions\") }

Write-Host ("site files: " + $staticFiles.Count + "  functions: " + $funcFiles.Count)
if ($DryRun) { $staticFiles | ForEach-Object { "  " + $_.FullName.Substring($Source.Length + 1) }; $funcFiles | ForEach-Object { "  [fn] " + $_.FullName.Substring($Source.Length + 1) }; return }

# --- 组装到发布目录（作为 wrangler 项目根：静态在根，functions 在根级） ---
if (Test-Path -LiteralPath $OutDir) { Remove-Item -LiteralPath $OutDir -Recurse -Force }
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
foreach ($file in $staticFiles) {
    $rel = $file.FullName.Substring($Source.Length + 1)
    $dest = Join-Path $OutDir $rel
    $destDir = Split-Path $dest -Parent
    if (-not (Test-Path -LiteralPath $destDir)) { New-Item -ItemType Directory -Path $destDir -Force | Out-Null }
    Copy-Item -LiteralPath $file.FullName -Destination $dest -Force
}
foreach ($file in $funcFiles) {
    $rel = $file.FullName.Substring($Source.Length + 1)
    $dest = Join-Path $OutDir $rel
    $destDir = Split-Path $dest -Parent
    if (-not (Test-Path -LiteralPath $destDir)) { New-Item -ItemType Directory -Path $destDir -Force | Out-Null }
    Copy-Item -LiteralPath $file.FullName -Destination $dest -Force
}
# wrangler 配置：声明静态根为当前目录，供 deploy 识别根级 functions/
'{"name":"' + $ProjectName + '","pages_build_output_dir":".","compatibility_date":"2026-12-27"}' | Set-Content -LiteralPath (Join-Path $OutDir "wrangler.jsonc") -Encoding utf8
Write-Host ("assembled: " + $OutDir)

# --- 取账户 ID（用于绑定自定义域名） ---
$accounts = Invoke-RestMethod -Method Get -Uri "$CfApi/accounts" -Headers $Headers -TimeoutSec 30
if (-not $accounts.success) { throw "读取 Cloudflare 账户失败：" + ($accounts.errors | ConvertTo-Json -Compress) }
$accountId = $accounts.result[0].id
Write-Host ("account: " + $accounts.result[0].name + " (" + $accountId + ")")

# --- 确保 Pages 项目存在（wrangler 不会自动创建项目） ---
$projList = Invoke-RestMethod -Method Get -Uri "$CfApi/accounts/$accountId/pages/projects" -Headers $Headers -TimeoutSec 30
$projExists = @($projList.result | Where-Object { $_.name -eq $ProjectName }).Count -gt 0
if (-not $projExists) {
    $pb = @{ name = $ProjectName; production_branch = $Branch } | ConvertTo-Json -Compress
    Invoke-RestMethod -Method Post -Uri "$CfApi/accounts/$accountId/pages/projects" -Headers $Headers -Body $pb -TimeoutSec 30 | Out-Null
    Write-Host ("pages project created: " + $ProjectName)
} else {
    Write-Host ("pages project exists: " + $ProjectName)
}

# --- wrangler 直传到 Pages（在组装目录内执行，读 wrangler.jsonc 识别根级 functions/） ---
$env:CLOUDFLARE_API_TOKEN = $Token
Push-Location $OutDir
try {
    Write-Host "wrangler pages deploy ..."
    & npx --yes wrangler@latest pages deploy --project-name $ProjectName --branch $Branch --commit-dirty=true
    if ($LASTEXITCODE -ne 0) { throw "wrangler pages deploy 退出码 " + $LASTEXITCODE }
} finally { Pop-Location }

# --- 绑定自定义域名（已存在则跳过） ---
if ($Domain) {
    $domains = Invoke-RestMethod -Method Get -Uri "$CfApi/accounts/$accountId/pages/projects/$ProjectName/domains" -Headers $Headers -TimeoutSec 30
    $existing = @($domains.result | Where-Object { $_.name -eq $Domain })
    if ($existing.Count -eq 0) {
        $body = @{ name = $Domain } | ConvertTo-Json -Compress
        Invoke-RestMethod -Method Post -Uri "$CfApi/accounts/$accountId/pages/projects/$ProjectName/domains" -Headers $Headers -Body $body -TimeoutSec 30 | Out-Null
        Write-Host ("custom domain bound: " + $Domain)
    } else {
        Write-Host ("custom domain already bound: " + $Domain)
    }
}

Write-Host ("done: https://" + $Domain)
