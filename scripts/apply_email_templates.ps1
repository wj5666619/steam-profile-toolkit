# 汉化 Supabase 各认证邮件模板（保留 {{ .ConfirmationURL }} 等占位符）。
#
# 用法：
#   .\scripts\apply_email_templates.ps1 -DryRun
#   .\scripts\apply_email_templates.ps1
#
# 凭证读取：env SUPABASE_ACCESS_TOKEN -> 凭据管理器 target=supabase:access-token。
# 只改邮件标题/正文，不触碰 SMTP 与其他认证配置。

param(
    [string]$Token,
    [string]$ProjectRef = "ujdfmmzvjppxigxspiou",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

function Read-Cred([string]$target) {
    $src = @'
using System;using System.Runtime.InteropServices;
public static class EmCred {
 [StructLayout(LayoutKind.Sequential)] struct C { public uint Flags;public uint Type;public IntPtr Target;public IntPtr Comment;public long LastWritten;public uint BlobSize;public IntPtr Blob;public uint Persist;public uint AttrCount;public IntPtr Attrs;public IntPtr Alias;public IntPtr UserName; }
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool CredReadW(string t,uint ty,uint f,out IntPtr c);
 [DllImport("advapi32.dll")] static extern void CredFree(IntPtr c);
 public static void R(string t,out string u,out byte[] b){ IntPtr p;b=new byte[0];u="";if(!CredReadW(t,1,0,out p))throw new Exception("no cred");try{var x=Marshal.PtrToStructure<C>(p);u=Marshal.PtrToStringUni(x.UserName)??"";if(x.BlobSize>0){b=new byte[x.BlobSize];Marshal.Copy(x.Blob,b,0,(int)x.BlobSize);}}finally{CredFree(p);} }
}
'@
    if (-not ([System.Management.Automation.PSTypeName]"EmCred").Type) { Add-Type -TypeDefinition $src -Language CSharp }
    $u = ""; $b = [byte[]]@()
    [EmCred]::R($target, [ref]$u, [ref]$b)
    if ($b.Length -gt 0) { return [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10) }
    return $u
}

if ([string]::IsNullOrWhiteSpace($Token)) { $Token = $env:SUPABASE_ACCESS_TOKEN }
if ([string]::IsNullOrWhiteSpace($Token)) { try { $Token = Read-Cred "supabase:access-token" } catch {} }
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) { throw "缺少 Supabase PAT（env SUPABASE_ACCESS_TOKEN 或凭据 supabase:access-token）" }

$card = "margin:0 0 18px;color:#333;line-height:1.6;"
$foot = "margin:0;color:#999;font-size:12px;"
$btn  = 'style="display:inline-block;padding:11px 24px;border-radius:10px;background:linear-gradient(135deg,#4fd1e6,#a78bfa);color:#ffffff;text-decoration:none;font-weight:600;"'

$body = [ordered]@{
    mailer_subjects_recovery                = "重置你的密码 · SteamCanvas"
    mailer_templates_recovery_content       = @"
<h2 style="margin:0 0 12px;font-size:20px;">重置你的密码</h2>
<p style="$card">我们收到了重置你账号密码的请求。点击下面的按钮设置新密码：</p>
<p style="margin:0 0 18px;"><a href="{{ .ConfirmationURL }}" $btn>重置密码</a></p>
<p style="margin:0 0 6px;color:#666;font-size:13px;">按钮打不开？把下面链接复制到浏览器打开：</p>
<p style="margin:0 0 18px;"><a href="{{ .ConfirmationURL }}" style="color:#7c5cff;word-break:break-all;">{{ .ConfirmationURL }}</a></p>
<p style="$foot">若你没有申请重置密码，忽略这封邮件即可。</p>
"@
    mailer_subjects_magic_link              = "你的登录链接 · SteamCanvas"
    mailer_templates_magic_link_content     = @"
<h2 style="margin:0 0 12px;font-size:20px;">登录 SteamCanvas</h2>
<p style="$card">点击下面的按钮登录，该链接有时效且仅可使用一次。</p>
<p style="margin:0 0 18px;"><a href="{{ .ConfirmationURL }}" $btn>登录</a></p>
<p style="$foot">若你没有申请登录，忽略这封邮件即可。</p>
"@
    mailer_subjects_email_change            = "确认新邮箱 · SteamCanvas"
    mailer_templates_email_change_content   = @"
<h2 style="margin:0 0 12px;font-size:20px;">确认新邮箱地址</h2>
<p style="$card">点击下面的按钮，确认把 {{ .NewEmail }} 设为你的新邮箱地址。</p>
<p style="margin:0 0 18px;"><a href="{{ .ConfirmationURL }}" $btn>确认新邮箱</a></p>
<p style="$foot">若你没有修改邮箱，忽略这封邮件即可。</p>
"@
    mailer_subjects_invite                  = "你收到了邀请 · SteamCanvas"
    mailer_templates_invite_content         = @"
<h2 style="margin:0 0 12px;font-size:20px;">你收到了邀请</h2>
<p style="$card">邀请你创建 SteamCanvas 账号，点击下面的按钮接受邀请。</p>
<p style="margin:0 0 18px;"><a href="{{ .ConfirmationURL }}" $btn>接受邀请</a></p>
<p style="$foot">若你没有收到邀请，忽略这封邮件即可。</p>
"@
    mailer_subjects_email_changed_notification = "邮箱已更换 · SteamCanvas"
    mailer_templates_email_changed_notification_content = @"
<h2 style="margin:0 0 12px;font-size:20px;">邮箱地址已更换</h2>
<p style="$card">你的账号邮箱已从 {{ .OldEmail }} 更换为 {{ .Email }}。</p>
<p style="$foot">若这不是你的操作，请立即联系管理员。</p>
"@
    mailer_subjects_password_changed_notification = "密码已修改 · SteamCanvas"
    mailer_templates_password_changed_notification_content = @"
<h2 style="margin:0 0 12px;font-size:20px;">密码已修改</h2>
<p style="$card">你的账号密码最近被修改。</p>
<p style="$foot">若这不是你的操作，请立即重置密码并联系管理员。</p>
"@
    mailer_subjects_reauthentication        = "{{ .Token }} 是你的验证码"
    mailer_templates_reauthentication_content = @"
<h2 style="margin:0 0 12px;font-size:20px;">身份验证</h2>
<p style="$card">使用下面的验证码完成身份验证，验证码有时效。</p>
<p style="margin:0 0 18px;font-size:22px;font-weight:700;letter-spacing:2px;">{{ .Token }}</p>
"@
}

$json = $body | ConvertTo-Json -Depth 5
Write-Host "邮件模板字段：$($body.Keys -join ', ')"
if ($DryRun) { Write-Host "[DryRun] 未发送请求。"; return }

$api = "https://api.supabase.com/v1/projects/$ProjectRef/config/auth"
$headers = @{ Authorization = "Bearer $Token"; "Content-Type" = "application/json" }
$resp = Invoke-RestMethod -Method Patch -Uri $api -Headers $headers -Body $json -TimeoutSec 30
Write-Host "模板汉化完成。recovery = $($resp.mailer_subjects_recovery)"
