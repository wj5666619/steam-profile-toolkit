# 部署 Supabase Edge Function（CLI --use-api，服务端 bundle，无需 Docker / 本地 Deno）。
#
# 用法：
#   .\scripts\deploy_edge_function.ps1 -Slug notify-followers
#
# 凭证：env SUPABASE_ACCESS_TOKEN -> 凭据管理器 target=supabase:access-token。
# 函数源码目录：supabase/functions/<slug>/index.ts。

param(
    [Parameter(Mandatory = $true)][string]$Slug,
    [string]$ProjectRef = "ujdfmmzvjppxigxspiou",
    [switch]$VerifyJwt
)

$ErrorActionPreference = "Stop"

function Read-Cred([string]$target) {
    $src = @'
using System;using System.Runtime.InteropServices;
public static class EfCred {
 [StructLayout(LayoutKind.Sequential)] struct C { public uint Flags;public uint Type;public IntPtr Target;public IntPtr Comment;public long LastWritten;public uint BlobSize;public IntPtr Blob;public uint Persist;public uint AttrCount;public IntPtr Attrs;public IntPtr UserName; }
 [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool CredReadW(string t,uint ty,uint f,out IntPtr c);
 [DllImport("advapi32.dll")] static extern void CredFree(IntPtr c);
 public static void R(string t,out string u,out byte[] b){ IntPtr p;b=new byte[0];u="";if(!CredReadW(t,1,0,out p))throw new Exception("no cred");try{var x=Marshal.PtrToStructure<C>(p);u=Marshal.PtrToStringUni(x.UserName)??"";if(x.BlobSize>0){b=new byte[x.BlobSize];Marshal.Copy(x.Blob,b,0,(int)x.BlobSize);}}finally{CredFree(p);} }
}
'@
    if (-not ([System.Management.Automation.PSTypeName]"EfCred").Type) { Add-Type -TypeDefinition $src -Language CSharp }
    $u = ""; $b = [byte[]]@()
    [EfCred]::R($target, [ref]$u, [ref]$b)
    if ($b.Length -gt 0) { return [Text.Encoding]::Unicode.GetString($b).TrimEnd([char]0, [char]13, [char]10) }
    return $u
}

if ([string]::IsNullOrWhiteSpace($env:SUPABASE_ACCESS_TOKEN)) {
    try { $env:SUPABASE_ACCESS_TOKEN = Read-Cred "supabase:access-token" } catch {}
}
if ([string]::IsNullOrWhiteSpace($env:SUPABASE_ACCESS_TOKEN)) { throw "缺少 Supabase PAT（env SUPABASE_ACCESS_TOKEN 或凭据 supabase:access-token）" }

$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    $cliArgs = @("functions", "deploy", $Slug, "--remote=$ProjectRef", "--use-api", "--yes")
    if (-not $VerifyJwt) { $cliArgs += "--no-verify-jwt" }
    & npx --yes supabase @cliArgs
    if ($LASTEXITCODE -ne 0) { throw "supabase functions deploy 退出码 $LASTEXITCODE" }
} finally {
    Pop-Location
}
