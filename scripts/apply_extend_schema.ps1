# 执行 Supabase 增量 SQL（Management API database/query，postgres 超户可 DDL）。
#
# 用法：
#   .\scripts\apply_extend_schema.ps1 -DryRun
#   .\scripts\apply_extend_schema.ps1
#
# 凭证：env SUPABASE_ACCESS_TOKEN -> 凭据管理器 target=supabase:access-token。

param(
    [string]$Token,
    [string]$ProjectRef = "ujdfmmzvjppxigxspiou",
    [string]$SqlFile = "website\supabase\upgrade_extend.sql",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

function Read-Cred([string]$target) {
    $src = @'
using System;using System.Runtime.InteropServices;
public static class EmCred3 {
 [StructLayout(LayoutKind.Sequential)] struct C { public uint Flags;public uint Type;public IntPtr Target;public IntPtr Comment;public long LastWritten;public uint BlobSize;public IntPtr Blob;public uint Persist;public uint AttrCount;public IntPtr Attrs;public IntPtr UserName; }
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool CredReadW(string t,uint ty,uint f,out IntPtr c);
 [DllImport("advapi32.dll")] static extern void CredFree(IntPtr c);
 public static void R(string t,out string u,out byte[] b){ IntPtr p;b=new byte[0];u="";if(!CredReadW(t,1,0,out p))throw new Exception("no cred");try{var x=Marshal.PtrToStructure<C>(p);u=Marshal.PtrToStringUni(x.UserName)??"";if(x.BlobSize>0){b=new byte[x.BlobSize];Marshal.Copy(x.Blob,b,0,(int)x.BlobSize);}}finally{CredFree(p);} }
}
'@
    if (-not ([System.Management.Automation.PSTypeName]"EmCred3").Type) { Add-Type -TypeDefinition $src -Language CSharp }
    $u = ""; $b = [byte[]]@()
    [EmCred3]::R($target, [ref]$u, [ref]$b)
    if ($b.Length -gt 0) { return [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10) }
    return $u
}

if ([string]::IsNullOrWhiteSpace($Token)) { $Token = $env:SUPABASE_ACCESS_TOKEN }
if ([string]::IsNullOrWhiteSpace($Token)) { try { $Token = Read-Cred "supabase:access-token" } catch {} }
if (-not $DryRun -and [string]::IsNullOrWhiteSpace($Token)) { throw "缺少 Supabase PAT（env SUPABASE_ACCESS_TOKEN 或凭据 supabase:access-token）" }

$sql = Get-Content -LiteralPath $SqlFile -Raw -Encoding UTF8
if ([string]::IsNullOrWhiteSpace($sql)) { throw "SQL 文件为空：$SqlFile" }

$body = @{ query = $sql } | ConvertTo-Json -Depth 5
Write-Host "SQL 长度：$($sql.Length) 字符"
if ($DryRun) { Write-Host "[DryRun] 未发送请求。"; return }

$api = "https://api.supabase.com/v1/projects/$ProjectRef/database/query"
$headers = @{ Authorization = "Bearer $Token"; "Content-Type" = "application/json" }
$resp = Invoke-RestMethod -Method Post -Uri $api -Headers $headers -Body $body -TimeoutSec 60
Write-Host "执行完成：$($resp | ConvertTo-Json -Depth 5 -Compress)"
