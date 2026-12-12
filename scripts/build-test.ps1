$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$revision = '33efbf95624e58adbffac7d70090920603753acc'
$repo = 'build/geniex-qairt-plugin'
New-Item -ItemType Directory -Force build | Out-Null
if (!(Test-Path "$repo/.git")) {
    git init -q $repo
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
git -C $repo fetch -q --depth=1 https://github.com/qualcomm/geniex-qairt-plugin.git $revision
if ($LASTEXITCODE) { exit $LASTEXITCODE }
git -C $repo checkout -q --detach FETCH_HEAD
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$cc = "$env:ANDROID_HOME/ndk/27.0.12077973/toolchains/llvm/prebuilt/windows-x86_64/bin/aarch64-linux-android28-clang.cmd"
& $cc -O2 test/profile.c -o build/profile
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $cc -O2 "-I$repo/qnn-api/include" test/htp_relu.c -ldl -o build/htp_relu
exit $LASTEXITCODE
