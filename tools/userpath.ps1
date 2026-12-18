# Adds or removes one folder in the USER PATH (registry HKCU\Environment, no administrator needed).
# Dot-sourced by install.ps1 and uninstall.ps1:  . .\tools\userpath.ps1
#
# Set-UserPathEntry -Dir <folder> -Action add|remove [-Key <registry key>]
# Returns "added", "present", "removed" or "absent". An existing PATH keeps its entries and its type (REG_EXPAND_SZ,
# so %VARIABLES% in it keep working). Programs that are already open do not see a PATH change, but terminals opened
# afterwards do.
function Set-UserPathEntry {
    param(
        [Parameter(Mandatory)][string]$Dir,
        [Parameter(Mandatory)][ValidateSet("add", "remove")][string]$Action,
        [string]$Key = "HKCU:\Environment"
    )
    $want = $Dir.TrimEnd('\')
    $reg = Get-Item -Path $Key
    $raw = [string]$reg.GetValue("Path", "", [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    $dirs = @($raw -split ';' | Where-Object { $_ -ne "" })
    $same = { param($d) [Environment]::ExpandEnvironmentVariables($d).TrimEnd('\') -ieq $want }
    $has = @($dirs | Where-Object { & $same $_ }).Count -gt 0

    if ($Action -eq "add") {
        if ($has) { return "present" }
        $new = @($dirs) + $want
    } else {
        if (-not $has) { return "absent" }
        $new = @($dirs | Where-Object { -not (& $same $_) })
    }
    Set-ItemProperty -Path $Key -Name Path -Value ($new -join ';') -Type ExpandString

    if ($Key -eq "HKCU:\Environment") {
        # tell Explorer and other programs that the environment changed, so new terminals see it without a sign-out
        try {
            Add-Type -Namespace OcvWin32 -Name Native -ErrorAction Stop -MemberDefinition @'
[DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Auto)]
public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam, uint flags, uint timeout, out UIntPtr result);
'@
        } catch { }
        try {
            $res = [UIntPtr]::Zero
            [void][OcvWin32.Native]::SendMessageTimeout([IntPtr]0xffff, 0x1A, [UIntPtr]::Zero, "Environment", 2, 5000, [ref]$res)
        } catch { }
    }
    # this PowerShell session too
    $session = @($env:Path -split ';' | Where-Object { $_ -ne "" -and -not ($Action -eq "remove" -and (& $same $_)) })
    if ($Action -eq "add" -and -not ($session | Where-Object { & $same $_ })) { $session += $want }
    $env:Path = $session -join ';'
    if ($Action -eq "add") { return "added" } else { return "removed" }
}
