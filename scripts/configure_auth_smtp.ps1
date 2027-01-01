# 配置 Supabase 自定义 SMTP（当前 QQ 邮箱，可切 163/其他）并开启邮箱确认。
#
# 用法：
#   .\scripts\configure_auth_smtp.ps1 -DryRun
#   .\scripts\configure_auth_smtp.ps1
#   .\scripts\configure_auth_smtp.ps1 -Host_ smtp.163.com -Mail xxx@163.com -Code <163授权码>
#
# 凭证读取顺序（均不写进仓库）：
#   Supabase PAT  : env SUPABASE_ACCESS_TOKEN -> 凭据管理器 target=supabase:access-token
#   发件邮箱      : env SMTP_USER            -> 凭据管理器 target=smtp:user
#   SMTP 授权码   : env SMTP_PASS            -> 凭据管理器 target=smtp:pass
#
# 前置：邮箱网页后台 → 设置 → 账户/POP3-SMTP/IMAP → 开启 SMTP 服务 → 生成客户端授权码。
# 注意：SMTP 用户名是完整邮箱，密码是授权码（不是登录密码）；发件人地址必须是该邮箱本身。
# QQ: smtp.qq.com:465；163: smtp.163.com:465。

param(
    [string]$Token,
    [string]$Mail,
    [string]$Code,
    [string]$Host_ = "smtp.qq.com",
    [string]$Port = "465",
    [string]$SiteUrl = "https://steamcanvas.kz.ci/",
    [string]$SenderName = "SteamCanvas",
    [string]$ProjectRef = "ujdfmmzvjppxigxspiou",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

# --- 凭据读取：凭据管理器 Generic，UTF-16 blob ---
function Read-Cred([string]$target) {
    $src = @'
using System;using System.Runtime.InteropServices;
public static class SmCred {
 [StructLayout(LayoutKind.Sequential)]
 struct C { public uint Flags;public uint Type;public IntPtr Target;public IntPtr Comment;public long LastWritten;public uint BlobSize;public IntPtr Blob;public uint Persist;public uint AttrCount;public IntPtr Attrs;public IntPtr Alias;public IntPtr UserName; }
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
 static extern bool CredReadW(string t,uint ty,uint f,out IntPtr c);
 [DllImport("advapi32.dll")] static extern void CredFree(IntPtr c);
 public static void R(string t,out string u,out byte[] b){ IntPtr p;b=new byte[0];u="";if(!CredReadW(t,1,0,out p))throw new Exception("no cred");try{var x=Marshal.PtrToStructure<C>(p);u=Marshal.PtrToStringUni(x.UserName)??"";if(x.BlobSize>0){b=new byte[x.BlobSize];Marshal.Copy(x.Blob,b,0,(int)x.BlobSize);}}finally{CredFree(p);} }
}
'@
    if (-not ([System.Management.Automation.PSTypeName]"SmCred").Type) {
        Add-Type -TypeDefinition $src -Language CSharp
    }
    $u = ""; $b = [byte[]]@()
    [SmCred]::R($target, [ref]$u, [ref]$b)
    if ($b.Length -gt 0) { return [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10) }
    return $u
}

if ([string]::IsNullOrWhiteSpace($Token)) { $Token = $env:SUPABASE_ACCESS_TOKEN }
if ([string]::IsNullOrWhiteSpace($Token)) { try { $Token = Read-Cred "supabase:access-token" } catch {} }
if ([string]::IsNullOrWhiteSpace($Mail))  { $Mail  = $env:SMTP_USER }
if ([string]::IsNullOrWhiteSpace($Mail))  { try { $Mail  = Read-Cred "smtp:user" } catch {} }
if ([string]::IsNullOrWhiteSpace($Code))  { $Code  = $env:SMTP_PASS }
if ([string]::IsNullOrWhiteSpace($Code))  { try { $Code  = Read-Cred "smtp:pass" } catch {} }

if (-not $DryRun) {
    if ([string]::IsNullOrWhiteSpace($Token)) { throw "缺少 Supabase PAT（env SUPABASE_ACCESS_TOKEN 或凭据 supabase:access-token）" }
    if ([string]::IsNullOrWhiteSpace($Mail))  { throw "缺少发件邮箱（env SMTP_USER 或凭据 smtp:user）" }
    if ([string]::IsNullOrWhiteSpace($Code))  { throw "缺少 SMTP 授权码（env SMTP_PASS 或凭据 smtp:pass）" }
}

$body = [ordered]@{
    external_email_enabled          = $true
    mailer_autoconfirm              = $false
    mailer_secure_email_change_enabled = $true
    smtp_admin_email                = $Mail
    smtp_sender_name               = $SenderName
    smtp_host                      = $Host_
    smtp_port                      = $Port
    smtp_user                      = $Mail
    smtp_pass                      = $Code
    site_url                       = $SiteUrl
    uri_allow_list                 = "https://steamcanvas.kz.ci/**"
}

$json = $body | ConvertTo-Json -Depth 5
# 打印时遮蔽授权码，避免落进日志（授权码为空时不做替换）
$masked = $json
if (-not [string]::IsNullOrWhiteSpace($Code)) {
    $masked = $json -replace [Regex]::Escape($Code), "********"
}
Write-Host "PATCH body:"
Write-Host $masked

if ($DryRun) { Write-Host "[DryRun] 未发送请求。"; return }

$api = "https://api.supabase.com/v1/projects/$ProjectRef/config/auth"
$headers = @{ Authorization = "Bearer $Token"; "Content-Type" = "application/json" }

# 先读现状，便于核对字段名与回滚
try {
    $cur = Invoke-RestMethod -Method Get -Uri $api -Headers $headers -TimeoutSec 30
    Write-Host "current mailer_autoconfirm = $($cur.mailer_autoconfirm)"
} catch {
    Write-Host "读取现状失败（不阻断配置）：$($_.Exception.Message)"
}

$resp = Invoke-RestMethod -Method Patch -Uri $api -Headers $headers -Body $json -TimeoutSec 30
Write-Host "配置完成。"
Write-Host "smtp_host = $($resp.smtp_host)  smtp_port = $($resp.smtp_port)  autoconfirm = $($resp.mailer_autoconfirm)"
Write-Host "下一步：注册一个新邮箱触发确认邮件，实测是否送达；若 535/被拒，核对授权码与邮箱后台 SMTP 开关。"
