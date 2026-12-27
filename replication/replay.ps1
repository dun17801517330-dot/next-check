$ErrorActionPreference = 'Stop'
$Here = $PSScriptRoot
$TempDir = Join-Path $Here 'tmp'
New-Item -ItemType Directory -Path $TempDir -Force | Out-Null
$outFile = Join-Path $TempDir 'replay.txt'
if (-not ('Branches' -as [type])) { Add-Type -Path (Join-Path $Here 'src/Branches.cs') -CompilerOptions '/optimize' }
[Branches]::Run($Here,$outFile)
$original=Join-Path $Here 'data/results.txt'
if(Test-Path $original){
 $ref=([IO.File]::ReadAllText($original)).Replace("`r`n","`n").TrimEnd()
 $new=([IO.File]::ReadAllText($outFile)).Replace("`r`n","`n").TrimEnd()
 if ($ref -cne $new){throw "New replay differs from frozen results. Original retained."}
 "All five arms match reference output."
}
