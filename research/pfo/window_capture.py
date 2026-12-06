"""Capture the client area of this Tk window only, without reading the desktop."""
import ctypes as C
from ctypes import wintypes as W
import struct
import zlib

def render_window(root,out):
    u=C.windll.user32;g=C.windll.gdi32;ptr=C.c_void_p
    def func(lib,name,restype,*types):
        f=getattr(lib,name);f.restype=restype;f.argtypes=list(types);return f
    client=func(u,"GetClientRect",W.BOOL,ptr,C.POINTER(W.RECT));dc=func(u,"GetDC",ptr,ptr)
    compatible=func(g,"CreateCompatibleDC",ptr,ptr);bitmap=func(g,"CreateCompatibleBitmap",ptr,ptr,C.c_int,C.c_int)
    select=func(g,"SelectObject",ptr,ptr,ptr);paint=func(u,"PrintWindow",W.BOOL,ptr,ptr,W.UINT)
    bits=func(g,"GetDIBits",C.c_int,ptr,ptr,W.UINT,W.UINT,ptr,ptr,W.UINT)
    hwnd=root.winfo_id();rect=W.RECT();client(hwnd,C.byref(rect));w,h=rect.right,rect.bottom
    real=dc(hwnd);mem=compatible(real);bmp=bitmap(real,w,h);old=select(mem,bmp)
    try:
        if not paint(hwnd,mem,3):raise RuntimeError("native window capture failed")
        select(mem,old)
        header=struct.pack("<IiiHHIIiiII",40,w,-h,1,32,0,w*h*4,0,0,0,0)
        data=C.create_string_buffer(w*h*4)
        if bits(mem,bmp,0,h,data,C.create_string_buffer(header),0)!=h:raise RuntimeError("bitmap read failed")
        pixel=data.raw;scan=[]
        for y in range(h):
            row=pixel[y*w*4:(y+1)*w*4];rgb=bytearray(w*3)
            rgb[0::3]=row[2::4];rgb[1::3]=row[1::4];rgb[2::3]=row[0::4];scan.append(b"\0"+rgb)
        def chunk(name,v):return struct.pack(">I",len(v))+name+v+struct.pack(">I",zlib.crc32(name+v))
        out.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(scan)))+chunk(b"IEND",b""))
    finally:
        select(mem,old);func(g,"DeleteObject",W.BOOL,ptr)(bmp);func(g,"DeleteDC",W.BOOL,ptr)(mem);func(u,"ReleaseDC",C.c_int,ptr,ptr)(hwnd,real)
