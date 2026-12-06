param(
    [Parameter(Mandatory = $true)][string]$DataRoot,
    [Parameter(Mandatory = $true)][string]$ModelsRoot,
    [int]$Workers = 0
)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$vp = Join-Path ".venv-gpu" "Scripts\python.exe"
if (-not (Test-Path $vp)) { $vp = Join-Path ".venv" "Scripts\python.exe" }
if (-not (Test-Path $vp)) { throw "No .venv-gpu or .venv environment: run scripts/setup.ps1 first (never a global interpreter)." }
& $vp data-pipeline/fetch.py --data-root $DataRoot --models-root $ModelsRoot --check-paths
if ($LASTEXITCODE -ne 0) { throw "Set external CAOS_DATA_ROOT and CAOS_MODELS_ROOT before precompute." }
$env:CAOS_DATA_ROOT = $DataRoot
$env:CAOS_MODELS_ROOT = $ModelsRoot
# D-02: the measured lanes first, so the bake's real-samples stage reads the fresh GeoMet record and its validation
# stage checks all three lane records
& $vp data-pipeline/run_particles.py --data-root $DataRoot --models-root $ModelsRoot
if ($LASTEXITCODE -ne 0) { throw "Particle pipeline failed: $LASTEXITCODE" }
& $vp data-pipeline/run_geomet.py --data-root $DataRoot --models-root $ModelsRoot --fit-checkpoint
if ($LASTEXITCODE -ne 0) { throw "GeoMet LCT pipeline failed: $LASTEXITCODE" }
& $vp data-pipeline/run_iron_plant.py --data-root $DataRoot
if ($LASTEXITCODE -ne 0) { throw "Iron-plant soft-sensor pipeline failed: $LASTEXITCODE" }
$bakeArgs = @("--data-root", $DataRoot, "--models-root", $ModelsRoot)
if ($Workers -gt 0) { $bakeArgs += @("--workers", "$Workers") }
$bakeArgs += @("--checkpoint-dir", (Join-Path $ModelsRoot "oreflow\learning-jobs"))
$bakeArgs += @("--stage-checkpoint-dir", (Join-Path $ModelsRoot "oreflow\pipeline-stages"))
& $vp data-pipeline/run.py @bakeArgs
if ($LASTEXITCODE -ne 0) { throw "Process pipeline failed: $LASTEXITCODE" }
