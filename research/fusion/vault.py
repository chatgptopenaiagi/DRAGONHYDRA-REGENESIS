"""Two exact per-user Windows generic targets. Never enumerate the vault."""
import ctypes as C
from ctypes import wintypes as W
from uuid import UUID

IDS=("postgresql","sqlserver")
PREFIX="DragonHydraRegenesis/DatabaseCenter/v1/"
class VaultError(Exception):pass

class Credential(C.Structure):
    _fields_=[("Flags",W.DWORD),("Type",W.DWORD),("TargetName",W.LPWSTR),
              ("Comment",W.LPWSTR),("LastWritten",W.FILETIME),("BlobSize",W.DWORD),
              ("Blob",C.c_void_p),("Persist",W.DWORD),("AttributeCount",W.DWORD),
              ("Attributes",C.c_void_p),("TargetAlias",W.LPWSTR),("UserName",W.LPWSTR)]

def wipe(buf):
    if buf:buf[:]=bytes(len(buf))

class LocalVault:
    def __init__(self,test_id=None):
        if test_id is not None and not isinstance(test_id,UUID):raise ValueError("invalid test namespace")
        self.prefix=PREFIX if test_id is None else PREFIX+"test/"+test_id.hex+"/"
        self.api=C.WinDLL("Advapi32.dll",use_last_error=True)
        for name,args,ret in [("CredWriteW",[C.POINTER(Credential),W.DWORD],W.BOOL),
                              ("CredReadW",[W.LPCWSTR,W.DWORD,W.DWORD,C.POINTER(C.POINTER(Credential))],W.BOOL),
                              ("CredDeleteW",[W.LPCWSTR,W.DWORD,W.DWORD],W.BOOL),("CredFree",[C.c_void_p],None)]:
            f=getattr(self.api,name);f.argtypes=args;f.restype=ret
    def target(self,system):
        if system not in IDS:raise ValueError("unknown system")
        if self.prefix==PREFIX and system=="postgresql":return "PostgreSQL18"
        return self.prefix+system
    def save(self,system,user,password):
        target=self.target(system)
        if not isinstance(user,str) or not user.strip() or len(user)>128 or any(ord(c)<32 for c in user):
            raise ValueError("enter a valid database user")
        if not password or "\x00" in password:raise ValueError("invalid password")
        blob=bytearray(password,"utf-16-le")
        try:
            if len(blob)>2560:raise ValueError("password exceeds Windows credential limit")
            raw=(C.c_char*len(blob)).from_buffer(blob)
            cred=Credential(Type=1,TargetName=target,UserName=user,BlobSize=len(blob),Blob=C.addressof(raw),Persist=2)
            if not self.api.CredWriteW(C.byref(cred),0):raise VaultError("credential write failed")
        finally:wipe(blob)
    def read(self,system):
        pointer=C.POINTER(Credential)()
        if not self.api.CredReadW(self.target(system),1,0,C.byref(pointer)):
            if C.get_last_error()==1168:return None
            raise VaultError("credential read failed")
        try:
            c=pointer.contents
            if not c.UserName or not c.Blob or not 1<=c.BlobSize<=2560 or c.BlobSize%2:raise VaultError("invalid credential")
            data=bytearray(c.BlobSize)
            C.memmove((C.c_char*len(data)).from_buffer(data),c.Blob,len(data))
            C.memset(c.Blob,0,c.BlobSize)
            return c.UserName,data
        finally:self.api.CredFree(pointer)
    def remove(self,system):
        if not self.api.CredDeleteW(self.target(system),1,0) and C.get_last_error()!=1168:
            raise VaultError("credential removal failed")
