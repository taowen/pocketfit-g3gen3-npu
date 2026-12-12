$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$d='build/kernel'
$h="$d/headers"
$bin="$env:ANDROID_HOME/ndk/27.0.12077973/toolchains/llvm/prebuilt/windows-x86_64/bin"
$cc="$bin/clang.exe"
$inc=@('arch/arm64/include','arch/arm64/include/generated','include','arch/arm64/include/uapi','arch/arm64/include/generated/uapi','include/uapi','include/generated/uapi') | ForEach-Object {"-I$h/$_"}
$flags=@('--target=aarch64-linux-gnu','-nostdinc','-isystem',"$(& $cc -print-resource-dir)/include") + $inc + @('-include','linux/compiler-version.h','-include','linux/kconfig.h','-include','linux/compiler_types.h','-D__KERNEL__','-DMODULE','-DKBUILD_MODNAME="pocketfit_cdsp"','-D__KBUILD_MODNAME=kmod_pocketfit_cdsp','-O2','-fno-pic','-fno-common','-mgeneral-regs-only','-ffixed-x18','-fsanitize=shadow-call-stack','-fsanitize=kcfi','-mbranch-protection=pac-ret+leaf','-fstack-protector-strong','-mstack-protector-guard=sysreg','-mstack-protector-guard-reg=sp_el0')
$off=Select-String '^#define TSK_STACK_CANARY (\d+)' "$h/include/generated/asm-offsets.h"
$flags+="-mstack-protector-guard-offset=$($off.Matches[0].Groups[1].Value)"
& $cc @flags -c module/pocketfit_cdsp.c -o "$d/pocketfit_cdsp.o"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python "scripts/device_versions.py"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $cc @flags -c "$d/pocketfit_cdsp.mod.c" -o "$d/mod.o"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& "$bin/ld.lld.exe" -r --build-id=sha1 -T "module/modules.lds" "$d/pocketfit_cdsp.o" "$d/mod.o" -o "$d/pocketfit_cdsp.ko"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& "$bin/llvm-objcopy.exe" --set-section-flags .plt=alloc,load,readonly,code,contents --set-section-flags .init.plt=alloc,load,readonly,code,contents --set-section-flags .text.ftrace_trampoline=alloc,load,readonly,code,contents "$d/pocketfit_cdsp.ko" "build/pocketfit_cdsp.ko"
exit $LASTEXITCODE
