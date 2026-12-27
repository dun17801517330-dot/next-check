# Run in a new pwsh process to avoid type caching between versions.
$ErrorActionPreference = 'Stop'
$Here = $PSScriptRoot
$Stage = Join-Path $Here 'tmp/v03'
New-Item -ItemType Directory -Path $Stage -Force | Out-Null
python (Join-Path $Here 'src/holdout.py')
if ($LASTEXITCODE) {throw "Unexpected assignment list"}
Add-Type -Path (Join-Path $Here 'src/Branches.cs') -CompilerOptions '/optimize'
$Timer = [Diagnostics.Stopwatch]::StartNew()
[Branches]::Holdout($Here,(Join-Path $Stage 'results.txt'),(Join-Path $Stage 'probes.txt'))
$Timer.Stop()
"Batch wall time {0:F2} seconds including calibration, excluding build. Parallelism capped at 8." -f $Timer.Elapsed.TotalSeconds
"PowerShell $($PSVersionTable.PSVersion) / .NET $([Environment]::Version) / $([System.Runtime.InteropServices.RuntimeInformation]::OSDescription) / logical CPUs $([Environment]::ProcessorCount)"
foreach($Name in 'results.txt','probes.txt'){
    $Archive = Join-Path $Here "data/v03/$Name"
    if(Test-Path -LiteralPath $Archive){
        $Saved = [IO.File]::ReadAllLines($Archive)
        $Fresh = [IO.File]::ReadAllLines((Join-Path $Stage $Name))
        if(![Linq.Enumerable]::SequenceEqual([string[]]$Saved,[string[]]$Fresh)){
            throw "Mismatch with $Name. Archive unchanged."
        }
        "$Name matched."
    } else { "New output in tmp/v03/$Name" }
}
