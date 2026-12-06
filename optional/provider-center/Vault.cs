using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;

namespace Regenesis.Center {
internal interface IVault {
    byte[] Read(Provider provider, bool state);
    void Write(Provider provider, bool state, byte[] value);
    void Delete(Provider provider, bool state);
}
internal sealed class WindowsVault : IVault {
    const int Generic=1, PersistForUserOnComputer=2, NotFound=1168;
    readonly string prefix;
    internal WindowsVault() { prefix="DragonHydraRegenesis/ProviderCenter/v1/"; }
    internal WindowsVault(Guid isolatedTest) { prefix="DragonHydraRegenesis/ProviderCenter/Test/"+isolatedTest.ToString("N")+"/"; }
    internal string Target(Provider p,bool state) {
        if (!Object.ReferenceEquals(Catalog.Get(p.Id),p)) throw new ArgumentException();
        return prefix+(state?"state/":"credential/")+p.Id;
    }
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct Credential {
        public uint Flags,Type;
        [MarshalAs(UnmanagedType.LPWStr)] public string TargetName;
        public IntPtr Comment;
        public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
        public uint BlobSize;
        public IntPtr Blob;
        public uint Persist,AttributeCount;
        public IntPtr Attributes,TargetAlias,UserName;
    }
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern bool CredWriteW(ref Credential credential,uint flags);
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern bool CredReadW(string target,uint type,uint flags,out IntPtr ptr);
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern bool CredDeleteW(string target,uint type,uint flags);
    [DllImport("advapi32")] static extern void CredFree(IntPtr buffer);
    static void Wipe(IntPtr p,int size) { for(int i=0;i<size;i++) Marshal.WriteByte(p,i,0); }
    public void Write(Provider p,bool state,byte[] value) {
        if (value==null || value.Length<1 || value.Length>1024) throw new ArgumentException();
        string target=Target(p,state);
        IntPtr memory=Marshal.AllocHGlobal(value.Length);
        try {
            Marshal.Copy(value,0,memory,value.Length);
            var c=new Credential { Type=Generic,TargetName=target,Blob=memory,BlobSize=(uint)value.Length,Persist=PersistForUserOnComputer };
            if (!CredWriteW(ref c,0)) throw new Win32Exception(Marshal.GetLastWin32Error());
        } finally { Wipe(memory,value.Length); Marshal.FreeHGlobal(memory); }
    }
    public byte[] Read(Provider p,bool state) {
        IntPtr raw;
        if (!CredReadW(Target(p,state),Generic,0,out raw)) {
            int error=Marshal.GetLastWin32Error(); if(error==NotFound) return null;
            throw new Win32Exception(error);
        }
        try {
            var c=(Credential)Marshal.PtrToStructure(raw,typeof(Credential));
            if(c.BlobSize<1 || c.BlobSize>1024 || c.Blob==IntPtr.Zero) throw new InvalidOperationException();
            byte[] copy=new byte[c.BlobSize];
            Marshal.Copy(c.Blob,copy,0,copy.Length);
            Wipe(c.Blob,copy.Length);
            return copy;
        } finally { CredFree(raw); }
    }
    public void Delete(Provider p,bool state) {
        if(!CredDeleteW(Target(p,state),Generic,0)) {
            int e=Marshal.GetLastWin32Error(); if(e!=NotFound) throw new Win32Exception(e);
        }
    }
}
}
