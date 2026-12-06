"""Eight double-precision samples on the CUDA driver; no toolkit installation or PTX files."""
import ctypes as C
import csv,json
from pathlib import Path
PTX=b"""
.version 6.0
.target sm_52
.address_size 64
.visible .entry metric(.param .u64 P,.param .u64 Y,.param .u64 Out){
 .reg .u32 %i; .reg .u64 %a,%b,%c,%j; .reg .f64 %p,%y,%d,%loss,%py,%pp;
 mov.u32 %i,%tid.x; mul.wide.u32 %j,%i,8;
 ld.param.u64 %a,[P]; ld.param.u64 %b,[Y]; ld.param.u64 %c,[Out];
 add.u64 %a,%a,%j; add.u64 %b,%b,%j; add.u64 %c,%c,%j;
 ld.global.f64 %p,[%a]; ld.global.f64 %y,[%b];
 sub.rn.f64 %d,%p,%y; mul.rn.f64 %loss,%d,%d;
 mul.rn.f64 %py,%p,%y; mul.rn.f64 %pp,%p,%p;
 st.global.f64 [%c],%loss; st.global.f64 [%c+64],%py; st.global.f64 [%c+128],%pp;ret;
}"""
def main():
    with Path("fixture.csv").open() as f:rows=list(csv.DictReader(f))
    if len(rows)!=8:raise ValueError("fixed GPU shape")
    lib=C.WinDLL("nvcuda.dll",winmode=0x800)
    I,U,V,Q=C.c_int,C.c_uint,C.c_void_p,C.c_uint64
    def call(name,types,*args):
        f=getattr(lib,name);f.argtypes=types;f.restype=I;code=f(*args)
        if code:raise RuntimeError(name+" error "+str(code))
    call("cuInit",[U],0);dev=I();call("cuDeviceGet",[C.POINTER(I),I],C.byref(dev),0)
    ctx=V();call("cuDevicePrimaryCtxRetain",[C.POINTER(V),I],C.byref(ctx),dev)
    module=V();buffers=[];pushed=False
    try:
        call("cuCtxPushCurrent_v2",[V],ctx);pushed=True
        call("cuModuleLoadData",[C.POINTER(V),C.c_char_p],C.byref(module),PTX)
        fn=V();call("cuModuleGetFunction",[C.POINTER(V),V,C.c_char_p],C.byref(fn),module,b"metric")
        for size in (64,64,192):
            b=Q();call("cuMemAlloc_v2",[C.POINTER(Q),C.c_size_t],C.byref(b),size);buffers.append(b)
        for i,k in enumerate(("p","y")):
            data=(C.c_double*8)(*[float(r[k]) for r in rows])
            call("cuMemcpyHtoD_v2",[Q,V,C.c_size_t],buffers[i],C.cast(data,V),64)
        args=(V*3)(*[C.addressof(b) for b in buffers])
        call("cuLaunchKernel",[V,U,U,U,U,U,U,U,V,C.POINTER(V),V],fn,1,1,1,8,1,1,0,None,args,None)
        out=(C.c_double*24)();call("cuMemcpyDtoH_v2",[V,Q,C.c_size_t],C.cast(out,V),buffers[2],192)
        sp=sum(float(r["p"]) for r in rows);sy=sum(float(r["y"]) for r in rows)
        print(json.dumps({"brier":sum(out[:8])/8,"ols_slope":(sum(out[8:16])-sp*sy/8)/(sum(out[16:])-sp*sp/8),"device_buffers_bytes":320,"threads":8}))
    finally:
        for b in buffers:call("cuMemFree_v2",[Q],b)
        if module:call("cuModuleUnload",[V],module)
        if pushed:old=V();call("cuCtxPopCurrent_v2",[C.POINTER(V)],C.byref(old))
        call("cuDevicePrimaryCtxRelease_v2",[I],dev)
if __name__=="__main__":main()
