# Da a la ventana de Horas y a su acceso del menu Inicio el mismo identificador de aplicacion,
# para que Windows la muestre en la barra como programa propio (con su icono) y se pueda anclar.
param(
    [Parameter(Mandatory)][ValidateSet('ventana', 'acceso')][string]$Modo,
    [Parameter(Mandatory)][string]$Id,
    [string]$Ruta, [string]$Perfil, [string]$Orden, [string]$Icono, [string]$Nombre
)
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public static class IdApp {
    [StructLayout(LayoutKind.Sequential)] public struct PK { public Guid f; public uint p; }
    [StructLayout(LayoutKind.Explicit, Size = 24)] public struct PV { [FieldOffset(0)] public ushort vt; [FieldOffset(8)] public IntPtr p; }
    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IPropertyStore {
        [PreserveSig] int GetCount(out uint c);
        [PreserveSig] int GetAt(uint i, out PK k);
        [PreserveSig] int GetValue(ref PK k, out PV v);
        [PreserveSig] int SetValue(ref PK k, ref PV v);
        [PreserveSig] int Commit();
    }
    [DllImport("shell32.dll")] static extern int SHGetPropertyStoreForWindow(IntPtr h, ref Guid g, out IPropertyStore s);
    [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern int SHGetPropertyStoreFromParsingName(string r, IntPtr b, int m, ref Guid g, out IPropertyStore s);
    delegate bool Cada(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] static extern bool EnumWindows(Cada c, IntPtr l);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern int GetWindowTextLength(IntPtr h);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    static Guid IID = new Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99");
    static Guid APP = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3");
    static void Pon(IPropertyStore s, uint pid, string v) {
        PK k = new PK { f = APP, p = pid };
        PV x = new PV { vt = 31, p = Marshal.StringToCoTaskMemUni(v) };
        Marshal.ThrowExceptionForHR(s.SetValue(ref k, ref x));
    }
    static void Rellena(IPropertyStore s, string id, string orden, string icono, string nombre) {
        Pon(s, 5, id);
        if (!string.IsNullOrEmpty(orden)) { Pon(s, 2, orden); Pon(s, 3, icono); Pon(s, 4, nombre); }
        Marshal.ThrowExceptionForHR(s.Commit());
        Marshal.ReleaseComObject(s);
    }
    public static void Acceso(string ruta, string id) {
        IPropertyStore s;
        Marshal.ThrowExceptionForHR(SHGetPropertyStoreFromParsingName(ruta, IntPtr.Zero, 2, ref IID, out s));
        Rellena(s, id, null, null, null);
    }
    public static int Ventanas(int[] pids, string id, string orden, string icono, string nombre) {
        HashSet<uint> mios = new HashSet<uint>(); foreach (int p in pids) mios.Add((uint)p);
        int n = 0;
        EnumWindows(delegate (IntPtr h, IntPtr l) {
            uint p; GetWindowThreadProcessId(h, out p);
            StringBuilder c = new StringBuilder(64); GetClassName(h, c, 64);
            if (mios.Contains(p) && IsWindowVisible(h) && GetWindowTextLength(h) > 0 && c.ToString() == "Chrome_WidgetWin_1") {
                IPropertyStore s;
                if (SHGetPropertyStoreForWindow(h, ref IID, out s) == 0) { Rellena(s, id, orden, icono, nombre); n++; }
            }
            return true;
        }, IntPtr.Zero);
        return n;
    }
}
"@
if ($Modo -eq 'acceso') { [IdApp]::Acceso($Ruta, $Id); exit 0 }
# La ventana tarda un poco en aparecer: se espera hasta 30 s.
for ($i = 0; $i -lt 60; $i++) {
    $pids = @(Get-CimInstance Win32_Process -Filter "Name='chrome.exe' OR Name='msedge.exe'" |
        Where-Object { $_.CommandLine -and $_.CommandLine.Contains($Perfil) } | ForEach-Object { [int]$_.ProcessId })
    if ($pids.Count -and [IdApp]::Ventanas($pids, $Id, $Orden, $Icono, $Nombre) -gt 0) { exit 0 }
    Start-Sleep -Milliseconds 500
}
exit 1
