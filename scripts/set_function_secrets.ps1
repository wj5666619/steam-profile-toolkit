# 批量 upsert Supabase Edge Function 环境变量（secrets）。
#
# 用法（Resend 邮件渠道）：
#   .\scripts\set_function_secrets.ps1 -ResendKey re_xxx -MailFrom "SteamCanvas <noreply@steamcanvas.kz.ci>" -MailProvider resend
#   .\scripts\set_function_secrets.ps1 -ResendKey re_xxx -DryRun
#
# 通用：
#   .\scripts\set_function_secrets.ps1 -Pairs @{ FOO = "v1"; BAR = "v2" }
#
# 凭证：env SUPABASE_ACCESS_TOKEN -> 凭据管理器 target=supabase:access-token。
# secret 名不能以 SUPABASE_ 前缀；同名即覆盖（upsert）。

param(
    [string]$Token,
    [string]$ProjectRef = "ujdfmmzvjppxigxspiou",
    [string]$ResendKey,
    [string]$MailFrom,
    [string]$MailProvider,
    [hashtable]$Pairs,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

function Read-Cred([string]$target) {
    $src = @'
using System;using System.Runtime.InteropServices;
public static class FsCred {
 [StructLayout(LayoutKind.Sequential)] struct C { public uint Flags;public uint Type;public IntPtr Target;public IntPtr Comment;public long LastWritten;public uint BlobSize;public IntPtr Blob;public uint Persist;public uint AttrCount;public IntPtr Attrs;public IntPtr UserName; }
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool CredReadW(string t,uint ty,uint f,out IntPtr c);
 [DllImport("advapi32.dll")] static extern void CredFree(IntPtr c);
 public static void R(string t,out string u,out byte[] b){ IntPtr p;b=new byte[0];u="";if(!CredReadW(t,1,0,out p))throw new Exception("no cred");try{var x=Marshal.PtrToStructure<C>(p);u=Marshal.PtrToStringUni(x.UserName)??"";if(x.BlobSize>0){b=new byte[x.BlobSize];Marshal.Copy(x.Blob,b,0,(int)x.BlobSize);}}finally{CredFree(p);} }
}
'@
    if (-not ([System.Management.Automation.PSTypeName]"FsCred").Type) { Add-Type -TypeDefinition $src }
    $u = ""; $b = [byte[]]@()
    [FsCred]::R($target, [ref]$u, [ref]$b)
    if ($b.Length -gt 0) { return [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10) }
    return $u
}

if ([string]::IsNullOrWhiteSpace($Token)) { $Token = $env:SUPABASE_ACCESS_TOKEN }
if ([string]::IsNullOrWhiteSpace($Token)) { try { $Token = Read-Cred "supabase:access-token" } catch {} }

$secrets = [ordered]@{}
if ($Pairs) { foreach ($k in $Pairs.Keys) { $secrets[$k] = [string]$Pairs[$k] } }
if (-not [string]::IsNullOrWhiteSpace($ResendKey))   { $secrets["RESEND_API_KEY"] = $ResendKey }
if (-not [string]::IsNullOrWhiteSpace($MailFrom))    { $secrets["MAIL_FROM"] = $MailFrom }
if (-not [string]::IsNullOrWhiteSpace($MailProvider)){ $secrets["MAIL_PROVIDER"] = $MailProvider }

if ($secrets.Count -eq 0) { throw "没有要写入的 secret（用 -ResendKey / -MailFrom / -MailProvider / -Pairs）" }
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) { throw "缺少 Supabase PAT（env SUPABASE_ACCESS_TOKEN 或凭据 supabase:access-token）" }

$body = @($secrets.GetEnumerator() | ForEach-Object { @{ name = $_.Key; value = $_.Value } })
$json = $body | ConvertTo-Json -Depth 5
Write-Host "upsert secrets:"
foreach ($k in $secrets.Keys) { Write-Host ("  " + $k + " = " + $(if ($k -like "*KEY" -or $k -like "*PASS") { "********" } else { $secrets[$k] })) }

if ($DryRun) { Write-Host "[DryRun] 未发送请求。"; return }

$api = "https://api.supabase.com/v1/projects/$ProjectRef/secrets"
$headers = @{ Authorization = "Bearer $Token"; "Content-Type" = "application/json" }
$resp = Invoke-RestMethod -Method Post -Uri $api -Headers $headers -Body $json -TimeoutSec 30
Write-Host "secrets upsert 完成。"
Write-Host "提示：改完 Function 环境变量后需重新部署（deploy_edge_function.ps1）使新变量生效。"
